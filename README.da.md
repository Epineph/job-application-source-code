# Ansøgningsmateriale for Svend Heini Winther Johnsen

[English guide](README.md)

## Til dig, der har modtaget ansøgningen

**Vil du blot læse ansøgningen?** Åbn PDF-filen, hvis du har fået den
tilsendt. Har du modtaget en ZIP-fil med kildefilerne, kan du pakke den ud,
åbne mappen `job-application-plan` og læse `documents/da/cv.md` i en
teksteditor. [Dansk CV][da-cv] · [Engelsk CV][en-cv]

**Vil du se ansøgerens kontaktoplysninger?** Ansøgeren har allerede udfyldt
dem og oprettet den krypterede fil. Eventuel indtastning i JSON er
ansøgerens opgave. Du skal bruge ZIP-filen med `private/contact.gpg` og
modtage adgangskoden særskilt fra ansøgeren. Når du bygger den private udgave, bliver
du bedt om adgangskoden én gang. Derefter indsætter scriptet oplysningerne
automatisk. Den offentlige udgave kan bygges uden adgangskode.

### Byg et CV fra ZIP-filen

1. Pak hele ZIP-filen ud. Vælg **Udpak alle** i Windows. Åbn en terminal i
   den udpakkede mappe `job-application-plan`, hvor `build.ps1` og
   `build.sh` ligger.
2. Installer Python 3.8+ og Pandoc 2.19+ for at bygge HTML. Den private
   udgave kræver desuden GnuPG med Pinentry (Gpg4win på Windows). Åbn en
   ny terminal efter installationen.
   [Python til Windows][python-win] · [Pandoc][pandoc-win] · [Gpg4win][gpg-win]
3. Vælg **én** af kommandoerne nedenfor til dit system. Eksemplerne bygger
   det korte CV på dansk. Skift `da` til `en` for at få det engelske CV.

#### Windows PowerShell

```powershell
# Offentligt CV
.\build.ps1 -Language da -Document cv -Format html
```

```powershell
# CV med kontaktoplysninger
.\build.ps1 -WithContact -Language da -Document cv -Format html
```

#### Bash på Linux

```bash
# Offentligt CV
bash build.sh --language da --document cv --format html
```

```bash
# CV med kontaktoplysninger
bash build.sh --with-contact --language da --document cv --format html
```

Åbn `out/da/cv.html` for at læse den offentlige udgave eller
`out-private/da/cv.html` for at læse udgaven med kontaktoplysninger. Navn,
by og faglig baggrund fremgår af begge udgaver. I den private udgave
indeholder CV’erne og brevet til Forsvaret også mailadresse og telefonnummer.
En eventuel gadeadresse indgår kun i CV’erne. En færdig privat PDF- eller HTML-fil kan åbnes i en
PDF-læser eller browser og kopieres uden at indtaste adgangskoden igen.

**Vil du have en PDF**, skal du også installere WeasyPrint og skifte
`html` til `pdf` i kommandoen. På Windows skal du pakke Windows-udgaven af
WeasyPrint ud og føje mappen med `weasyprint.exe` til din brugers `Path`.
Filnavnet ender så på `.pdf`.
[WeasyPrint på Windows][weasy-win] · [WeasyPrint på Linux][weasy-linux]

**Hvis kontaktfilen mangler**, kan du læse eller bygge den offentlige
udgave. Ønsker du den private udgave, så bed ansøgeren om ZIP-filen med
`private/contact.gpg`. Ansøgeren leverer oplysningerne. Det eneste, du selv
skal indtaste for at låse dem op, er adgangskoden.

**Hvis Windows blokerer PowerShell-scriptet**, kan du køre Python-scriptet
direkte fra samme mappe. Her bygges det private danske CV.

```powershell
py -3 .\scripts\render.py --with-contact --language da --document cv --format html
```

## Til dig som ansøger

### Send ansøgningen

Skal modtageren blot læse dit færdige materiale, så send den ønskede PDF.
Vil modtageren genskabe dokumenterne, så send ZIP-filen med de redigerbare
kildefiler, skabelon, scripts og test. I en frisk kopi af projektet eller en
udpakket ZIP-fil oprettes dokumenterne i `out/` og `out-private/`, når du
kører byggescriptet.

**Har du allerede bygget et CV med dine kontaktoplysninger**, er den
krypterede fil klar. Kør blot eksportkommandoen i din egen projektmappe.

```bash
bash build.sh --share dist/job-application-source.zip
```

```powershell
.\build.ps1 -Share dist/job-application-source.zip
```

Kontrollér, at der står `with sealed contact details` i svaret. Send
`dist/job-application-source.zip`, og giv adgangskoden særskilt til
modtagere, der skal kunne se oplysningerne. `public sources only` betyder,
at ZIP-filen indeholder det offentlige materiale og byggeværktøjerne uden
kontaktfilen. Eksporten udelader Git-historik og tidligere byggede filer.

### Klargør kildefiler til et offentligt Git-repository

Brug den offentlige eksport til dette formål, også når du har en lokal
`private/contact.gpg`. Den krypterede kontaktfil udelades altid.

```bash
bash build.sh --share-public dist/job-application-public.zip
```

```powershell
.\build.ps1 -SharePublic dist/job-application-public.zip
```

Pak denne ZIP-fil ud i en ny mappe, og opret et nyt repository derfra.
Det oprindelige repository indeholder tidligere kontaktoplysninger i
Git-historikken, blandt andet en gadeadresse. I det aktuelle projekt
ignorerer Git `private/`, `out/`, `out-private/` og `dist/`. Vælger du selv
målmappen til en privat kørsel, så brug en mappe uden for projektet eller
under `out-private/`. Opbevar eventuelle ukrypterede JSON-kontaktfiler
uden for projektet eller under `private/`.

### Opret eller opdater dine kontaktoplysninger

**Dette trin udføres kun af ansøgeren**, første gang eller når de gemte
oplysninger skal erstattes. Kør `bash build.sh --set-contact` i Linux eller
`.\build.ps1 -SetContact` i PowerShell. Indtast mailadresse, telefonnummer og
eventuelt gadeadresse. GnuPG beder dig vælge en adgangskode og krypterer
oplysningerne i `private/contact.gpg`. Eksporter en ny ZIP-fil efter en
opdatering.

Har du allerede oplysningerne i en privat JSON-fil i UTF-8, kan du indlæse
den med `--set-contact --contact-file STI` eller `-SetContact -ContactFile STI`.
Tekstfelterne hedder `email`, `phone` og eventuelt `address`. Modtageren
bruger den krypterede fil. [GnuPG-manual][gnupg]

<!-- markdownlint-disable MD033 -->

<details>
<summary>Til ansøgeren, der vil bruge GnuPG direkte fra terminalen</summary>

Hvis du vil oprette samme krypterede fil direkte med GnuPG på Linux, kan du
køre følgende kommandoer fra projektmappen.

```bash
mkdir -p -m 700 private
export GPG_TTY="$(tty)"
(
  umask 077
  gpg --no-options --no-symkey-cache --cipher-algo AES256 \
    --symmetric --output private/contact.gpg
)
```

Skriv én linje JSON med dine egne oplysninger, mens GnuPG læser fra
terminalen. Tryk derefter på Enter og Ctrl+D. Indtast adgangskoden i
Pinentry. Lad `address` være tom, hvis gadeadressen skal udelades.

```json
{ "email": "DIN_MAILADRESSE", "phone": "DIT_TELEFONNUMMER", "address": "" }
```

Kør derefter `./build.sh --share dist/job-application-source.zip` for at få
den krypterede fil med i ZIP-filen.

</details>

<!-- markdownlint-enable MD033 -->

### Rediger og byg andre dokumenter

| Dokument                               | Dansk kildefil      | Engelsk kildefil      |
| -------------------------------------- | ------------------- | --------------------- |
| Kort CV                                | [Dansk][da-cv]      | [Engelsk][en-cv]      |
| Udførligt CV                           | [Dansk][da-full]    | [Engelsk][en-full]    |
| Profiltekster til LinkedIn og Jobindex | [Dansk][da-profile] | [Engelsk][en-profile] |
| Ansøgning til Forsvaret                | [Dansk][da-letter]  | [Engelsk][en-letter]  |
| Kort mailsvar                          | [Dansk][da-reply]   | [Engelsk][en-reply]   |
| Samtalenoter                           | [Dansk][da-notes]   | [Engelsk][en-notes]   |
| Gennemgang af materialet               | [Dansk][da-review]  | [Engelsk][en-review]  |

Udskift `[navn]` eller `[name]` i brevene inden brug. Kør `bash build.sh`
eller `.\build.ps1` for at bygge alle seks ansøgningsdokumenter på begge
sprog i både HTML og PDF. Tilføj `--with-contact` eller `-WithContact` for
at bygge den private udgave. Med standardvalgene giver hver kørsel 24 filer.

Vælg et dokument ved at angive filnavnet uden `.md`, eksempelvis `cv-full`.
Angiv en anden målmappe med `--output-dir "visning af dokumenter"` eller
`-OutputDir "visning af dokumenter"`. Relative stier regnes fra den mappe,
hvor du kører kommandoen. Se `bash build.sh --help` eller
`Get-Help .\build.ps1 -Examples`.

På Arch Linux hedder pakkerne til alle udgaver og formater `python`,
`pandoc-cli`, `python-weasyprint` og `gnupg`. Brug de samme skrifttyper og
programversioner for at genskabe PDF-layoutet. Linux-udgaven er kontrolleret
med Source Sans 3, Pandoc 3.11 og WeasyPrint 70.0. Kør testene med
`python3 -m unittest discover -s tests` eller `py -3 -m unittest discover -s tests`.

[da-cv]: documents/da/cv.md
[en-cv]: documents/en/cv.md
[da-full]: documents/da/cv-full.md
[en-full]: documents/en/cv-full.md
[da-profile]: documents/da/profile.md
[en-profile]: documents/en/profile.md
[da-letter]: documents/da/application-military-analytics.md
[en-letter]: documents/en/application-military-analytics.md
[da-reply]: documents/da/follow-up.md
[en-reply]: documents/en/follow-up.md
[da-notes]: documents/da/interview-notes.md
[en-notes]: documents/en/interview-notes.md
[da-review]: docs/review.da.md
[en-review]: docs/review.en.md
[python-win]: https://docs.python.org/3/using/windows.html
[pandoc-win]: https://pandoc.org/installing.html#windows
[weasy-linux]: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#linux
[weasy-win]: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows
[gnupg]: https://www.gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html
[gpg-win]: https://gpg4win.org/
