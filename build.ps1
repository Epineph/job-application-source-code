<#
.SYNOPSIS
  Build application documents, manage private contact details or export sources.
.DESCRIPTION
  Requires Python 3.8 or later. Rendering uses Pandoc 2.19 or later on PATH,
  plus WeasyPrint for PDFs. Public builds write to out. Private builds use
  GnuPG and write to out-private. Both directories are relative to this script.
.PARAMETER Language
  Choose da, en or all (default).
.PARAMETER Format
  Choose html, pdf or all (default).
.PARAMETER Document
  Choose cv, cv-full, profile, application-military-analytics, interview-notes,
  follow-up or all (default).
.PARAMETER OutputDir
  Use this render destination in place of the default. A relative path starts
  in the caller's current directory.
.PARAMETER WithContact
  Unlock the encrypted contact details for this build using GnuPG pinentry.
.PARAMETER SetContact
  Create or update private/contact.gpg. GnuPG pinentry prompts for the password.
.PARAMETER ContactFile
  With SetContact, read email, phone and optional address from this JSON file.
.PARAMETER Share
  Create a source ZIP including encrypted contact details when present.
.PARAMETER SharePublic
  Create a public source ZIP that omits the encrypted contact file.
.PARAMETER Help
  Show usage, prerequisites and examples.
.EXAMPLE
  .\build.ps1
.EXAMPLE
  .\build.ps1 -Language da -Document cv -Format pdf
.EXAMPLE
  .\build.ps1 -Language en -Format html -OutputDir ".\English preview"
.EXAMPLE
  .\build.ps1 -SetContact
.EXAMPLE
  .\build.ps1 -SetContact -ContactFile "..\contact.json"
.EXAMPLE
  .\build.ps1 -WithContact -Language en -Document cv -Format pdf
.EXAMPLE
  .\build.ps1 -Share ".\application-sources.zip"
.EXAMPLE
  .\build.ps1 -SharePublic ".\public-sources.zip"
#>
[CmdletBinding(PositionalBinding = $false)]
param(
  [string]$Language = 'all',
  [string]$Format = 'all',
  [string]$Document = 'all',
  [string]$OutputDir,
  [switch]$WithContact,
  [switch]$SetContact,
  [string]$ContactFile,
  [string]$Share,
  [string]$SharePublic,
  [Alias('h')][switch]$Help,
  [Parameter(DontShow = $true, ValueFromRemainingArguments = $true)]
  [string[]]$ExtraArgs
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
if ($Help -or $ExtraArgs -contains '--help') {
  Get-Help -Name $PSCommandPath -Full
  exit 0
}

# ------------------------------------------------------------------------------
$renderer = Join-Path (Join-Path $PSScriptRoot 'scripts') 'render.py'
$renderArgs = @($renderer)
# Pass explicit selectors so the shared CLI can check mode compatibility.
if ($PSBoundParameters.ContainsKey('Language')) {
  $renderArgs += @('--language', $Language)
}
if ($PSBoundParameters.ContainsKey('Format')) {
  $renderArgs += @('--format', $Format)
}
if ($PSBoundParameters.ContainsKey('Document')) {
  $renderArgs += @('--document', $Document)
}
if ($PSBoundParameters.ContainsKey('OutputDir')) {
  $renderArgs += @('--output-dir', $OutputDir)
}
if ($WithContact) { $renderArgs += '--with-contact' }
if ($SetContact) { $renderArgs += '--set-contact' }
if ($PSBoundParameters.ContainsKey('ContactFile')) {
  $renderArgs += @('--contact-file', $ContactFile)
}
if ($PSBoundParameters.ContainsKey('Share')) {
  $renderArgs += @('--share', $Share)
}
if ($PSBoundParameters.ContainsKey('SharePublic')) {
  $renderArgs += @('--share-public', $SharePublic)
}
if ($ExtraArgs) { $renderArgs += $ExtraArgs }

$names = if ([Environment]::OSVersion.Platform -eq 'Win32NT') {
  'py', 'python', 'python3'
} else {
  'python3', 'python'
}
$versionCheck = 'import sys; sys.exit(sys.version_info < (3, 8))'
foreach ($name in $names) {
  $command = Get-Command $name -CommandType Application -ErrorAction Ignore |
    Select-Object -First 1
  if ($null -eq $command) { continue }
  $launcherArgs = @()
  if ($name -eq 'py') { $launcherArgs += '-3' }
  & $command.Source @launcherArgs -c $versionCheck
  if ($LASTEXITCODE -eq 0) {
    & $command.Source @launcherArgs @renderArgs
    exit $LASTEXITCODE
  }
}

[Console]::Error.WriteLine('Install Python 3.8 or later and put it on PATH.')
exit 127
