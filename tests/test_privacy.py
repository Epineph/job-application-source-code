"""Exercise the CLI in a temporary project with synthetic contact details."""

import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ("render.py", "contact.py", "share.py", "document.html")
OTHER_SOURCES = (
  ".gitattributes", ".gitignore", "LICENSE", "README.md", "README.da.md",
  "build.sh", "build.ps1", "docs/review.en.md", "docs/review.da.md",
  "tests/test_privacy.py",
)
CVS = ("cv", "cv-full")
LETTER = "application-military-analytics"
DOCUMENTS = (*CVS, LETTER, "profile", "interview-notes", "follow-up")
NAME, CITY = "Robin Example", "Odense"
CONTACT = {
  "email": "robin+qa@example.invalid",
  "phone": "+45 00 00 00 00",
  "address": "Birkevej 7 & 8 <test-unit>",
}
PANDOC = unittest.skipUnless(shutil.which("pandoc"), "Pandoc is required")

# Run the real CLI and template. Replace only the GPG process boundary so
# the suite cannot open Pinentry, even if a workstation has an active agent.
RUN_CLI = """
import json, runpy, sys
from pathlib import Path
from unittest.mock import patch

entry = Path(sys.argv.pop(1))
sys.path.insert(0, str(entry.parent))
reply = json.load(sys.stdin)

if "--share-public" in sys.argv:
  vault = entry.parents[1] / "private/contact.gpg"
  def guard_vault(event, args):
    if event == "open" and isinstance(args[0], str):
      if Path(args[0]).resolve() == vault:
        raise AssertionError("Public export attempted to open the contact file.")
  sys.addaudithook(guard_vault)

def decrypt(options, data, status, failure_message):
  if reply is None:
    raise AssertionError("A public operation attempted to invoke GPG.")
  if reply is False:
    raise RuntimeError(failure_message)
  return json.dumps(reply).encode("utf-8")

with patch("contact.run_gpg", side_effect=decrypt):
  runpy.run_path(str(entry), run_name="__main__")
"""


class PrivacyTests(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.base = Path(temp.name)
    self.repo = self.base / "application materials"
    self.expected = set(OTHER_SOURCES)
    for name in OTHER_SOURCES:
      self.write(name, b"Public test source\n")
    for name in RUNTIME:
      relative = f"scripts/{name}"
      self.write(relative, (ROOT / relative).read_bytes())
      self.expected.add(relative)
    for lang in ("da", "en"):
      for slug in DOCUMENTS:
        relative = f"documents/{lang}/{slug}.md"
        marker = ""
        if slug in CVS:
          marker = "<!--private-cv-contact-->"
        elif slug == LETTER:
          marker = "<!--private-letter-contact-->"
        self.write(relative, f"# {slug}\n\n{NAME}\n\n{CITY}{marker}\n".encode())
        self.expected.add(relative)

  def write(self, name, data):
    path = self.repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path

  def cli(self, *args, contact=None, success=True):
    if contact is not None:
      self.write("private/contact.gpg", b"fixture for the mocked decryptor")
    result = subprocess.run(
      [sys.executable, "-c", RUN_CLI, str(self.repo / "scripts/render.py"),
       *map(str, args)],
      cwd=self.repo, input=json.dumps(contact), capture_output=True,
      encoding="utf-8", timeout=60, check=False,
      env=dict(os.environ, GNUPGHOME=str(self.base / "isolated-gpg")),
    )
    self.assertEqual(result.returncode == 0, success, result.stderr)
    return result

  @PANDOC
  def test_public_and_unlocked_html(self):
    self.cli("--format", "html", "--with-contact", contact=CONTACT)
    self.cli("--format", "html")
    for lang in ("da", "en"):
      for slug in DOCUMENTS:
        with self.subTest(lang=lang, document=slug):
          file = Path(lang) / (slug + ".html")
          public = (self.repo / "out" / file).read_text(encoding="utf-8")
          private = (self.repo / "out-private" / file).read_text(encoding="utf-8")
          for output in (public, private):
            self.assertIn(NAME, output)
            self.assertIn(CITY, output)
            self.assertNotIn("<!--private-", output)
          for field, value in CONTACT.items():
            self.assertNotIn(value, unquote(html.unescape(public)))
            expected = slug in CVS or (slug == LETTER and field != "address")
            self.assertEqual(value in html.unescape(private), expected, field)
          self.assertNotIn("<test-unit>", private)
          if slug in CVS:
            self.assertIn(html.escape(CONTACT["address"]), private)

  @PANDOC
  def test_address_is_optional(self):
    result = dict(CONTACT)
    del result["address"]
    self.cli("--with-contact", "--language", "en", "--document", "cv",
             "--format", "html", contact=result)
    output = (self.repo / "out-private/en/cv.html").read_text(encoding="utf-8")
    self.assertIn(CONTACT["email"], output)
    self.assertNotIn("test-unit", output)

  def test_failed_unlock_preserves_outputs(self):
    public = self.write("out/en/cv.html", b"last public CV")
    private = self.write("out-private/en/cv.html", b"last private CV")
    result = self.cli("--with-contact", "--format", "html",
                      contact=False, success=False)
    self.assertIn("unlock", result.stderr.lower())
    self.assertEqual(public.read_bytes(), b"last public CV")
    self.assertEqual(private.read_bytes(), b"last private CV")
    self.assertEqual(list((self.repo / "out-private").rglob("*.html")), [private])

  def test_private_output_rejects_public_locations(self):
    public = self.write("out/en/cv.html", b"public")
    for destination in (self.repo / "out", self.repo / "out/nested", self.repo):
      with self.subTest(destination=destination):
        result = self.cli("--with-contact", "--format", "html", "--language",
                          "en", "--document", "cv", "--output-dir", destination,
                          contact=CONTACT, success=False)
        self.assertIn("public", result.stderr.lower())
        self.assertEqual(public.read_bytes(), b"public")

  def test_private_output_rejects_linked_language_directory(self):
    public = self.write("out/en/cv.html", b"public")
    custom = self.base / "preview"
    custom.mkdir()
    try:
      (custom / "en").symlink_to(public.parent, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
      self.skipTest(f"Directory symlinks unavailable: {exc}")
    result = self.cli("--with-contact", "--format", "html", "--language", "en",
                      "--document", "cv", "--output-dir", custom,
                      contact=CONTACT, success=False)
    self.assertIn("public", result.stderr.lower())
    self.assertEqual(public.read_bytes(), b"public")

  def test_share_exports_only_public_sources(self):
    omitted = (
      ".git/config", ".git/refs/heads/backup", ".git/objects/aa/history",
      "out/en/cv.html", "out-private/da/cv.pdf", "private/contact.json",
      "documents/en/stray.md", "scripts/extra.py", "notes.txt",
    )
    sentinel = b"private fixture bytes from an unlisted file"
    for name in omitted:
      self.write(name, sentinel)
    destination = self.base / "application sources.zip"
    self.cli("--share", destination)
    with zipfile.ZipFile(destination) as archive:
      names = archive.namelist()
      self.assertCountEqual(names, ["job-application-plan/" + path
                                    for path in self.expected])
      for name in names:
        self.assertNotIn(sentinel, archive.read(name))

  def test_share_rejects_plaintext_under_vault_filename(self):
    destination = self.base / "previous.zip"
    destination.write_bytes(b"last successful archive")
    for data in (json.dumps(CONTACT).encode(), "Østergade 7".encode()):
      with self.subTest(data=data):
        self.write("private/contact.gpg", data)
        self.cli("--share", destination, success=False)
        self.assertEqual(destination.read_bytes(), b"last successful archive")

  def test_share_public_omits_existing_contact_file(self):
    # A synthetic OpenPGP packet prefix suffices for the ZIP header check.
    packet = bytes.fromhex("c3 0d 04 09 03 02") + bytes(10)
    self.write("private/contact.gpg", packet)
    destination = self.base / "application.zip"
    member = "job-application-plan/private/contact.gpg"
    self.cli("--share", destination)
    with zipfile.ZipFile(destination) as archive:
      self.assertEqual(archive.read(member), packet)
    # Updating the same ZIP must also remove the previously included member.
    result = self.cli("--share-public", destination)
    self.assertIn("public sources only", result.stdout)
    with zipfile.ZipFile(destination) as archive:
      self.assertCountEqual(archive.namelist(), [
        "job-application-plan/" + name for name in self.expected
      ])


if __name__ == "__main__":
  unittest.main()
