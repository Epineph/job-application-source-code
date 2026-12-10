"""Package the public sources and optional sealed contact details for sharing."""

import os
import re
import stat
import tempfile
import zipfile
from pathlib import Path

SOURCE_FILES = (
  ".gitattributes",
  ".gitignore",
  "LICENSE",
  "README.md",
  "README.da.md",
  "build.sh",
  "build.ps1",
  "scripts/render.py",
  "scripts/document.html",
  "scripts/contact.py",
  "scripts/share.py",
  "docs/review.en.md",
  "docs/review.da.md",
  "tests/test_privacy.py",
)
VAULT = "private/contact.gpg"


# ------------------------------------------------------------------------------
def source_stat(root, relative):
  """Check every component, including Windows directory junctions."""
  current = root
  target = root / relative
  for part in relative.parts:
    current = current / part
    status = current.lstat()
    attributes = getattr(status, "st_file_attributes", 0)
    reparse_point = attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    if stat.S_ISLNK(status.st_mode) or reparse_point:
      raise ValueError(f"Cannot share a linked source path: {relative}.")
    if current != target and not stat.S_ISDIR(status.st_mode):
      raise ValueError(f"Expected a source directory for {relative}.")
  if not stat.S_ISREG(status.st_mode) or status.st_nlink > 1:
    raise ValueError(f"Expected a regular file with one link: {relative}.")
  return status


def has_gpg_header(data):
  """Recognize GnuPG's initial binary symmetric-key packet (OpenPGP type 3)."""
  if len(data) < 8:
    return False
  tag, length = data[:2]
  # In the legacy format, the tag encodes the number of length octets.
  header_size = {0x8C: 2, 0x8D: 3, 0x8E: 5}.get(tag)
  if tag == 0xC3:
    if length < 192:
      header_size = 2
    elif length < 224:
      header_size = 3
    elif length == 255:
      header_size = 6
  return header_size is not None and data[header_size] in (4, 5, 6)


def read_member(root, name):
  relative = Path(name)
  try:
    expected = source_stat(root, relative)
  except FileNotFoundError:
    if name == VAULT:
      return None
    raise ValueError(f"Missing source ZIP file: {name}.") from None

  flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
  flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
  with os.fdopen(os.open(root / relative, flags), "rb") as source:
    opened = os.fstat(source.fileno())
    if not os.path.samestat(expected, opened):
      raise ValueError(f"Source changed while opening {name}. Retry the export.")
    data = source.read()
    final = source_stat(root, relative)
    if (not os.path.samestat(opened, final) or opened.st_size != len(data)
        or opened.st_size != final.st_size
        or opened.st_mtime_ns != final.st_mtime_ns):
      raise ValueError(f"Source changed while reading {name}. Retry the export.")

  # Catch ordinary plaintext accidentally saved with the vault's filename.
  if name == VAULT and not has_gpg_header(data):
    raise ValueError("The contact file lacks the expected binary GnuPG header.")
  return data


def make_source_zip(root, destination, languages, documents, *,
                    include_contact=True):
  """Write the reviewed file list to a fresh archive, then replace the target."""
  root = Path(root).resolve(strict=True)
  destination = Path(destination).absolute()
  if destination.suffix.lower() != ".zip":
    raise ValueError("Choose a .zip filename for the shared source archive.")
  if destination.is_symlink():
    raise ValueError("Choose a regular file as the source ZIP destination.")

  if not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", part)
             for part in (*languages, *documents)):
    raise ValueError("Invalid language or document name for the source ZIP.")
  members = set(SOURCE_FILES)
  members.update(f"documents/{lang}/{slug}.md"
                 for lang in languages for slug in documents)
  if include_contact:
    members.add(VAULT)

  destination.parent.mkdir(parents=True, exist_ok=True)
  with tempfile.TemporaryDirectory(
    prefix=".share-", dir=destination.parent
  ) as temp:
    staged = Path(temp) / "source.zip"
    has_vault = False
    with zipfile.ZipFile(staged, "w") as archive:
      for name in sorted(members):
        data = read_member(root, name)
        if data is None:
          continue
        # Fixed timestamps and Unix modes make identical inputs reproducible.
        info = zipfile.ZipInfo("job-application-plan/" + name)
        info.create_system = 3
        mode = 0o755 if name == "build.sh" else 0o644
        if name == VAULT:
          has_vault = True
          mode = 0o600
        info.external_attr = (stat.S_IFREG | mode) << 16
        archive.writestr(info, data)
    staged.chmod(0o600)
    staged.replace(destination)

  contents = "with sealed contact details" if has_vault else "public sources only"
  print(f"Wrote {destination} ({contents}).")
