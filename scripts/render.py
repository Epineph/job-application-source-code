#!/usr/bin/env python3
"""Build the English and Danish application documents from either shell."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from contact import contact_fragment, load_contact, set_contact
from share import make_source_zip

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scripts" / "document.html"
LANGUAGES = ("da", "en")
FORMATS = ("html", "pdf")
DOCUMENTS = (
  "cv",
  "cv-full",
  "profile",
  "application-military-analytics",
  "interview-notes",
  "follow-up",
)
CONTACT_KINDS = {
  "cv": "cv",
  "cv-full": "cv",
  "application-military-analytics": "letter",
}


# ------------------------------------------------------------------------------
def arguments():
  parser = argparse.ArgumentParser(
    prog="build",
    description="Build public or private documents, or export the sources.",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""Requirements
  Python 3.8+. Rendering needs Pandoc 2.19+ and PDF also needs WeasyPrint.
  Setting or unlocking contact details needs GnuPG with a working pinentry.

Examples
  ./build.sh
  ./build.sh --language da --document cv --format pdf
  ./build.sh --language en --format html --output-dir "English preview"
  ./build.sh --set-contact
  ./build.sh --set-contact --contact-file "/path/to/contact.json"
  ./build.sh --with-contact --language en --document cv --format pdf
  ./build.sh --share job-application-sources.zip
  ./build.sh --share-public public-sources.zip""",
  )
  mode = parser.add_mutually_exclusive_group()
  mode.add_argument(
    "--with-contact", action="store_true",
    help="Unlock contact details for this build (default output: out-private/).",
  )
  mode.add_argument(
    "--set-contact", action="store_true",
    help="Enter or update encrypted contact details in private/contact.gpg.",
  )
  mode.add_argument(
    "--share", type=Path, metavar="ZIP",
    help="Create a source ZIP including encrypted contact details if present.",
  )
  mode.add_argument(
    "--share-public", type=Path, metavar="ZIP",
    help="Create a public source ZIP that omits the encrypted contact file.",
  )
  parser.add_argument(
    "--contact-file", type=Path, metavar="JSON",
    help="With --set-contact, read email, phone and optional address from JSON.",
  )
  for option, values, description in (
    ("--language", LANGUAGES, "language"),
    ("--format", FORMATS, "output format"),
    ("--document", DOCUMENTS, "document"),
  ):
    parser.add_argument(
      option, choices=(*values, "all"), type=str.lower,
      help=f"Select the {description} (default: all).",
    )
  parser.add_argument(
    "--output-dir", type=Path, metavar="PATH",
    help="Render destination. Defaults to out/ (public) or out-private/ "
         "(unlocked). Relative paths start in the current directory.",
  )
  args = parser.parse_args()
  if args.contact_file is not None and not args.set_contact:
    parser.error("--contact-file can only be used with --set-contact")
  selectors = (args.language, args.format, args.document, args.output_dir)
  if any((args.set_contact, args.share, args.share_public)) and any(selectors):
    parser.error("--set-contact, --share and --share-public take no render selectors "
                 "(--language, --format, --document, --output-dir)")
  return args


def selection(value, choices):
  return choices if value in (None, "all") else (value,)


def relative_files(languages, documents, formats):
  return [
    Path(language) / f"{name}.{fmt}"
    for language in languages for name in documents for fmt in formats
  ]


def check_private_output(output, files):
  # Resolve both sides, since an existing language directory or file may link
  # elsewhere. Keep the public distribution out of any unlocked destination.
  public = ROOT / "out"
  public_files = relative_files(LANGUAGES, DOCUMENTS, FORMATS)
  protected = [public.resolve()]
  protected.extend((public / relative).resolve() for relative in public_files)
  proposed = [output]
  proposed.extend((output / relative).resolve() for relative in files)
  for path in proposed:
    for other in protected:
      if path == other or other in path.parents or path in other.parents:
        raise ValueError("Private output overlaps public out/. "
                         "Choose a separate output directory.")


def require_command(name):
  path = shutil.which(name)
  if path is None:
    raise RuntimeError(f"Install {name} and put its executable on PATH.")
  return str(Path(path).absolute())


def convert(command, source, expected):
  try:
    subprocess.run(command, cwd=source.parent, check=True)
  except subprocess.CalledProcessError as error:
    raise RuntimeError(
      f"{Path(command[0]).name} exited with status {error.returncode} "
      f"while building {source.parent.name}/{expected.name}."
    ) from error
  if not expected.is_file() or expected.stat().st_size == 0:
    raise RuntimeError(f"The renderer produced no content for {expected.name}.")


def fill_contact(html, source, contact):
  content = html.read_text(encoding="utf-8")
  kind = CONTACT_KINDS.get(source.stem)
  if kind:
    marker = f"<!--private-{kind}-contact-->"
    if content.count(marker) != 1:
      raise ValueError(f"{source} must render exactly one {marker} marker.")
    content = content.replace(marker, contact_fragment(contact, kind))
  if "<!--private-" in content:
    raise ValueError(f"{source} contains an unexpected private marker.")
  if kind:
    with html.open("w", encoding="utf-8", newline="\n") as rendered:
      rendered.write(content)


def render(source, destination, formats, pandoc, weasyprint, contact):
  with source.open(encoding="utf-8-sig") as document:
    first_line = next((line.strip() for line in document if line.strip()), "")
  if not first_line.startswith("# ") or not first_line[2:].strip():
    raise ValueError(f"{source} must begin with a Markdown title (# Heading).")

  html = destination.with_suffix(".html")
  convert([
    pandoc, "--from=markdown", "--to=html5", "--standalone",
    "--embed-resources", "--eol=lf", "--template", str(TEMPLATE),
    "--metadata", f"lang={source.parent.name}",
    "--metadata", f"pagetitle={first_line[2:].strip()}",
    "--variable", f"document-kind={source.stem}",
    "--output", str(html), str(source),
  ], source, html)
  fill_contact(html, source, contact)
  if "pdf" in formats:
    pdf = destination.with_suffix(".pdf")
    convert([weasyprint, str(html), str(pdf)], source, pdf)


def publish(staging, output, files, private=False):
  # A PDF held open by a Windows viewer can prevent replacement. Save the
  # previous versions so an error in the middle can restore the selected set.
  previous = staging / "previous"
  for relative in files:
    target = output / relative
    target.parent.mkdir(mode=0o700 if private else 0o777, exist_ok=True)
    if private:
      (staging / relative).chmod(0o600)
    elif target.is_file() and not target.is_symlink():
      shutil.copymode(target, staging / relative)
    if target.exists() or target.is_symlink():
      backup = previous / relative
      backup.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(target, backup, follow_symlinks=False)

  installed = []
  try:
    for relative in files:
      (staging / relative).replace(output / relative)
      installed.append(relative)
  except (OSError, KeyboardInterrupt):
    for relative in reversed(installed):
      backup = previous / relative
      target = output / relative
      if backup.exists() or backup.is_symlink():
        backup.replace(target)
      else:
        target.unlink()
    raise


def main():
  args = arguments()
  vault = ROOT / "private" / "contact.gpg"
  if args.set_contact:
    set_contact(vault, source_file=args.contact_file)
    print(f"Saved encrypted contact details to {vault}.")
    return
  destination = args.share or args.share_public
  if destination is not None:
    make_source_zip(ROOT, destination, LANGUAGES, DOCUMENTS,
                    include_contact=args.share is not None)
    return

  languages = selection(args.language, LANGUAGES)
  documents = selection(args.document, DOCUMENTS)
  formats = selection(args.format, FORMATS)
  files = relative_files(languages, documents, formats)
  default_output = ROOT / ("out-private" if args.with_contact else "out")
  output = (args.output_dir or default_output).resolve()
  contact = None
  if args.with_contact:
    check_private_output(output, files)
    contact = load_contact(vault)
  pandoc = require_command("pandoc")
  weasyprint = require_command("weasyprint") if "pdf" in formats else None
  output.mkdir(
    mode=0o700 if args.with_contact else 0o777, parents=True, exist_ok=True,
  )

  # Keep staging on the destination filesystem for atomic per-file renames.
  with tempfile.TemporaryDirectory(prefix=".build-", dir=output) as temp:
    staging = Path(temp)
    for language in languages:
      (staging / language).mkdir()
      for name in documents:
        relative = Path(language) / name
        source = (ROOT / "documents" / relative).with_suffix(".md")
        print(f"Rendering {relative.as_posix()}", flush=True)
        render(source, staging / relative, formats, pandoc, weasyprint, contact)
    publish(staging, output, files, private=args.with_contact)
  print(f"Wrote {len(files)} {'file' if len(files) == 1 else 'files'} "
        f"under {output}.")


if __name__ == "__main__":
  try:
    main()
  except (OSError, ValueError, RuntimeError) as error:
    sys.exit(f"Build failed: {error}")
  except KeyboardInterrupt:
    sys.exit(130)
