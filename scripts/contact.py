#!/usr/bin/env python3
"""Store optional contact details in a passphrase-protected OpenPGP file."""

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import quote

# A contact record contains two or three lines of text.
MAX_JSON_BYTES = 64 * 1024


def validated_contact(value):
  if not isinstance(value, dict) or set(value) - {"email", "phone", "address"}:
    raise ValueError("Use a JSON object with email, phone and optional address.")
  contact = {}
  for field in ("email", "phone", "address"):
    text = value.get(field, "")
    if not isinstance(text, str) or any(
      unicodedata.category(char) in {"Cc", "Cs", "Zl", "Zp"} for char in text
    ):
      raise ValueError(f"The {field} field must be a single line of text.")
    if text.strip():
      contact[field] = text.strip()

  if not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+", contact.get("email", "")):
    raise ValueError("Enter one email address in the email field.")
  if not any(char.isdecimal() for char in contact.get("phone", "")):
    raise ValueError("Enter a phone number in the phone field.")
  return contact


def parse_contact(data):
  try:
    value = json.loads(data.decode("utf-8-sig"))
  except (ValueError, RecursionError):
    raise ValueError("The contact record must be valid UTF-8 JSON.") from None
  return validated_contact(value)


def read_contact_file(path, limit):
  with Path(path).open("rb") as stream:
    data = stream.read(limit + 1)
  if len(data) > limit:
    raise ValueError("The contact file exceeds the supported size.")
  return data


def run_gpg(options, data, required_status, failure_message):
  executable = shutil.which("gpg")
  if not executable:
    raise RuntimeError("Install GnuPG with Pinentry and put gpg on PATH.")
  # GnuPG reads the document from stdin. Only its local Pinentry handles the
  # passphrase. Keep status and diagnostics out of the application logs.
  env = os.environ.copy()
  if os.name == "posix" and sys.stdin.isatty():
    env.setdefault("GPG_TTY", os.ttyname(sys.stdin.fileno()))
  result = subprocess.run(
    [executable, "--no-options", "--batch", "--no-tty", "--no-symkey-cache",
     "--pinentry-mode", "ask", "--status-fd", "2", "--output", "-", *options],
    input=data, capture_output=True, env=env, check=False,
  )
  prefix = b"[GNUPG:] "
  status = {
    line[len(prefix):].partition(b" ")[0]
    for line in result.stderr.splitlines() if line.startswith(prefix)
  }
  if (
    result.returncode or not result.stdout or not required_status.issubset(status)
  ):
    raise RuntimeError(failure_message)
  return result.stdout


def set_contact(vault, source_file=None):
  """Collect contact fields and atomically replace the encrypted file."""
  if source_file is None:
    if not sys.stdin.isatty():
      raise ValueError("Use an interactive terminal or supply --contact-file.")
    try:
      contact = validated_contact({
        "email": input("Email address: "),
        "phone": input("Phone number: "),
        "address": input("Street address (optional, Enter to skip): "),
      })
    except EOFError:
      raise ValueError("Contact entry was interrupted.") from None
  else:
    contact = parse_contact(read_contact_file(source_file, MAX_JSON_BYTES))

  data = json.dumps(contact, ensure_ascii=False).encode("utf-8")
  if len(data) > MAX_JSON_BYTES:
    raise ValueError("The contact record exceeds the supported size.")
  ciphertext = run_gpg(
    ["--cipher-algo", "AES256", "--symmetric"], data, {b"END_ENCRYPTION"},
    "Could not encrypt contact details. Check that local GnuPG Pinentry "
    "is available and finish its passphrase prompt.",
  )
  vault = Path(vault)
  vault.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
  descriptor, temp = tempfile.mkstemp(prefix=".contact-", dir=vault.parent)
  try:
    with os.fdopen(descriptor, "wb") as stream:
      stream.write(ciphertext)
    os.replace(temp, vault)
  finally:
    Path(temp).unlink(missing_ok=True)


def load_contact(vault):
  """Return contact fields only after successful decryption and validation."""
  try:
    ciphertext = read_contact_file(vault, MAX_JSON_BYTES * 2)
  except FileNotFoundError:
    raise RuntimeError(
      "The encrypted contact file is missing. Ask the sender for a ZIP "
      "containing private/contact.gpg, or run the public build. "
      "Only the author needs --set-contact."
    ) from None
  data = run_gpg(
    ["--max-output", str(MAX_JSON_BYTES), "--decrypt"], ciphertext,
    {b"NEED_PASSPHRASE_SYM", b"DECRYPTION_OKAY"},
    "Could not unlock the contact file. Check the passphrase, the encrypted "
    "file and the availability of local GnuPG Pinentry.",
  )
  return parse_contact(data)


def contact_fragment(contact, kind):
  """Render the contact slot for a CV or letter using escaped field values."""
  if kind not in {"cv", "letter"}:
    raise ValueError("Unknown contact field placement.")
  if contact is None:
    return ""
  email = contact["email"]
  mailto = html.escape("mailto:" + quote(email, safe="@"), quote=True)
  link = f'<a href="{mailto}">{html.escape(email)}</a>'
  details = link + " · " + html.escape(contact["phone"])
  if kind == "letter":
    return "<br>" + details
  if contact.get("address"):
    details += "<br>" + html.escape(contact["address"])
  return " · " + details
