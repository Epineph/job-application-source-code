# Job application materials for Svend Heini Winther Johnsen

[Dansk vejledning](README.da.md)

## For the hiring team

**Just reading the application?** Open the PDF if the applicant sent one.
If you received the source ZIP, extract it, open the `job-application-plan`
folder and open `documents/en/cv.md` in a text editor.
[English CV][en-cv] · [Danish CV][da-cv]

**Want the applicant’s contact details?** The applicant has already filled
them in and prepared the encrypted file. Only the applicant enters details in JSON. You need the ZIP containing `private/contact.gpg` and the passphrase
the applicant gives you separately. The private build asks for that passphrase
once and inserts the details automatically. A public build needs no passphrase.

### Build a CV from the source ZIP

1. Extract the whole ZIP. On Windows, choose **Extract All**. Open a terminal
   in the extracted `job-application-plan` folder containing `build.ps1`
   and `build.sh`.
2. For HTML, install Python 3.8+ and Pandoc 2.19+. For the private edition
   also install GnuPG with Pinentry (Gpg4win on Windows). Open a fresh
   terminal after installing the tools.
   [Python for Windows][python-win] · [Pandoc][pandoc-win] · [Gpg4win][gpg-win]
3. Run **one** of the commands below for your system. These examples make
   the English short CV. Use `da` in place of `en` for Danish.

#### Windows PowerShell

```powershell
# Public CV
.\build.ps1 -Language en -Document cv -Format html
```

```powershell
# CV with contact details
.\build.ps1 -WithContact -Language en -Document cv -Format html
```

#### Linux Bash

```bash
# Public CV
bash build.sh --language en --document cv --format html
```

```bash
# CV with contact details
bash build.sh --with-contact --language en --document cv --format html
```

Open `out/en/cv.html` for the public copy or `out-private/en/cv.html` for
the copy with contact details. All editions show the applicant’s name, city
and professional record. In the private edition, the CV and the Defence
letter also show email and phone. Only the CVs include an optional street
address. A finished private PDF or HTML file opens directly in a PDF reader
or browser and can be copied without entering the passphrase again.

**For PDF**, also install WeasyPrint and change `html` to `pdf` in the
command. On Windows, unpack the WeasyPrint release and add the folder
containing `weasyprint.exe` to your user `Path`. The output filename then
ends in `.pdf`. [WeasyPrint for Windows][weasy-win] · [WeasyPrint on Linux][weasy-linux]

**If the contact file is missing**, you can read or build the public edition.
For the private edition, ask the applicant for the ZIP containing
`private/contact.gpg`. The sender supplies the details. Your only input
to unlock them is the passphrase.

**If Windows blocks the PowerShell script**, you can run its Python entry
point from the same directory. This example builds the private English CV.

```powershell
py -3 .\scripts\render.py --with-contact --language en --document cv --format html
```

## For the applicant

### Send the application

For a reader who just wants to see the finished application, send the PDF you
want them to read. For someone who wants to reproduce the build, send the
source ZIP. It contains the editable sources, template, scripts and tests.
A fresh checkout or unpacked ZIP gets its `out/` and `out-private/` files
when a build runs.

**If you already built a CV with your contact details**, your encrypted file
is ready. Run just the export command in your own project directory.

```bash
bash build.sh --share dist/job-application-source.zip
```

```powershell
.\build.ps1 -Share dist/job-application-source.zip
```

Look for `with sealed contact details` in the output. Send
`dist/job-application-source.zip`, then give authorised readers the
passphrase separately. `public sources only` means the ZIP contains the
public documents and build tools, with no contact file. The export excludes
Git history and previous outputs.

### Prepare sources for a public Git repository

Use the public export for this purpose, even when your local
`private/contact.gpg` exists. It always omits the encrypted contact file.

```bash
bash build.sh --share-public dist/job-application-public.zip
```

```powershell
.\build.ps1 -SharePublic dist/job-application-public.zip
```

Extract this public ZIP into a new directory and use those files to start a
fresh repository. The original repository’s history contains earlier contact
details, including a street address. In the current project, Git ignores
`private/`, `out/`, `out-private/` and `dist/`. For private builds with a
custom output directory, choose a location outside the repository or inside
`out-private/`. Keep any plaintext contact JSON outside the repository or
inside `private/`.

### Create or update your contact details

**Only the applicant performs this step**, on first use or to replace the
stored details. Run `bash build.sh --set-contact` on Linux or
`.\build.ps1 -SetContact` in PowerShell. Enter your email, phone and optional
street address. GnuPG prompts you to choose a passphrase and encrypts the
record as `private/contact.gpg`. Export a new ZIP after updating the record.

If you already keep the fields in a private UTF-8 JSON file, import it with
`--set-contact --contact-file PATH` or `-SetContact -ContactFile PATH`. Its
string fields are `email`, `phone` and optional `address`. Recipients use the
encrypted result. [GnuPG manual][gnupg]

<!-- markdownlint-disable MD033 -->

<details>
<summary>For the applicant who prefers the GnuPG command line</summary>

To make the same encrypted file directly with GnuPG on Linux, run these
commands from the project directory.

```bash
mkdir -p -m 700 private
export GPG_TTY="$(tty)"
(
  umask 077
  gpg --no-options --no-symkey-cache --cipher-algo AES256 \
    --symmetric --output private/contact.gpg
)
```

In the terminal input for GnuPG, enter one JSON line with your own values,
then press Enter and Ctrl+D. Enter the passphrase in Pinentry. An empty
`address` leaves the street address out.

```json
{ "email": "YOUR_EMAIL", "phone": "YOUR_PHONE", "address": "" }
```

Then run `./build.sh --share dist/job-application-source.zip` to include it.

</details>

<!-- markdownlint-enable MD033 -->

### Edit and build other documents

| Document                       | English source        | Danish source        |
| ------------------------------ | --------------------- | -------------------- |
| Short CV                       | [English][en-cv]      | [Danish][da-cv]      |
| Full CV                        | [English][en-full]    | [Danish][da-full]    |
| LinkedIn and Jobindex profiles | [English][en-profile] | [Danish][da-profile] |
| Danish Defence letter          | [English][en-letter]  | [Danish][da-letter]  |
| Short follow-up email          | [English][en-reply]   | [Danish][da-reply]   |
| Interview notes                | [English][en-notes]   | [Danish][da-notes]   |
| Editorial review               | [English][en-review]  | [Danish][da-review]  |

Replace `[name]` or `[navn]` in the letters before use. To build all six
application documents in both languages and both formats, run `bash build.sh`
or `.\build.ps1`. Add `--with-contact` or `-WithContact` for a private build.
Each invocation produces 24 files with those default selections.

Choose a document by its filename without `.md`, such as `cv-full`. To
choose a destination, use `--output-dir "application preview"` or
`-OutputDir "application preview"`. Relative paths start in your current
directory. See `bash build.sh --help` or `Get-Help .\build.ps1 -Examples`.

On Arch Linux the packages for all editions and formats are `python`,
`pandoc-cli`, `python-weasyprint` and `gnupg`. For matching PDF layout,
use the same fonts and renderer versions. The Linux build was checked with
Source Sans 3, Pandoc 3.11 and WeasyPrint 70.0. To run the regression tests,
use `python3 -m unittest discover -s tests` or `py -3 -m unittest discover -s tests`.

[en-cv]: documents/en/cv.md
[da-cv]: documents/da/cv.md
[en-full]: documents/en/cv-full.md
[da-full]: documents/da/cv-full.md
[en-profile]: documents/en/profile.md
[da-profile]: documents/da/profile.md
[en-letter]: documents/en/application-military-analytics.md
[da-letter]: documents/da/application-military-analytics.md
[en-reply]: documents/en/follow-up.md
[da-reply]: documents/da/follow-up.md
[en-notes]: documents/en/interview-notes.md
[da-notes]: documents/da/interview-notes.md
[en-review]: docs/review.en.md
[da-review]: docs/review.da.md
[python-win]: https://docs.python.org/3/using/windows.html
[pandoc-win]: https://pandoc.org/installing.html#windows
[weasy-linux]: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#linux
[weasy-win]: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows
[gnupg]: https://www.gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html
[gpg-win]: https://gpg4win.org/
