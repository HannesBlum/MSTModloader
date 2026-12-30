# MSTModloader - Installer fuer Windows
# Wird von "Windows_installieren.bat" aufgerufen.
#
# 1. sucht die MST-Lernapp (MSTLernapp*.exe); keine gefunden -> Abbruch
# 2. kopiert den MSTModloader nach %LOCALAPPDATA%\MSTModloader; ist er schon installiert,
#    wird er aktualisiert (vorhandene Mods und Einstellungen bleiben erhalten)
# 3. laedt das offizielle Python 3.12.10 (embeddable) von python.org und prueft die Pruefsumme
# 4. entpackt die exe nach ...\MSTModloader\app (die exe selbst bleibt unveraendert)
#    und traegt sie in loader_config.json ein
# 5. legt Verknuepfungen auf dem Desktop und im Startmenue an

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$PY_VERSION = "3.12.10"
$PY_URL = "https://www.python.org/ftp/python/$PY_VERSION/python-$PY_VERSION-embed-amd64.zip"
$PY_SHA256 = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"

$quelle = Split-Path $PSScriptRoot -Parent
$ziel = Join-Path $env:LOCALAPPDATA "MSTModloader"

function Abbruch($text) {
    Write-Host ""
    Write-Host "ABBRUCH: $text" -ForegroundColor Red
    exit 1
}

Write-Host "=== MSTModloader - Installation fuer Windows ===" -ForegroundColor Cyan


# ---------------------------------------------------------------- 1. App suchen
Write-Host "Suche die MST-Lernapp ..."
$orte = @(
    $quelle,
    (Split-Path $quelle -Parent),
    [Environment]::GetFolderPath("Desktop"),
    (Join-Path $env:USERPROFILE "Downloads"),
    [Environment]::GetFolderPath("MyDocuments"),
    $env:OneDrive,
    (Join-Path $env:LOCALAPPDATA "Programs"),
    $env:ProgramFiles,
    ${env:ProgramFiles(x86)},
    $env:USERPROFILE
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -Unique

# Hoechste Versionsnummer im Dateinamen gewinnt (2.10 vor 2.9), ohne Nummer zuletzt;
# bei gleicher Version der erste Fundort in der Reihenfolge oben
function AppVersion($name) {
    if ($name -match '\d+(\.\d+){1,3}') { return [version]$Matches[0] }
    return [version]"0.0"
}
$treffer = @()
foreach ($ort in $orte) {
    $treffer += @(Get-ChildItem -Path $ort -Filter "MSTLernapp*.exe" -File -Recurse -Depth 3 -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notlike "$ziel*" } | Sort-Object FullName)
}
$exe = $null
$beste = $null
foreach ($t in $treffer) {
    $v = AppVersion $t.Name
    if (($null -eq $beste) -or ($v -gt $beste)) { $exe = $t.FullName; $beste = $v }
}
if (-not $exe) {
    Abbruch ("Keine MST-Lernapp gefunden (gesucht: MSTLernapp*.exe auf Desktop, in Downloads, " +
             "Dokumenten, OneDrive, Programme und im Benutzerordner). Bitte die Lernapp zuerst " +
             "herunterladen und die zip entpacken, dann den Installer erneut starten.")
}
Write-Host "  gefunden: $exe" -ForegroundColor Green

# ---------------------------------------------------------------- 2. Dateien kopieren
Write-Host "Installiere nach $ziel ..."
New-Item -ItemType Directory -Force -Path $ziel, "$ziel\installer", "$ziel\mods" | Out-Null
foreach ($f in @("MSTModloader.py", "README.md", "DOKUMENTATION.md")) {
    if (Test-Path "$quelle\$f") { Copy-Item "$quelle\$f" "$ziel\$f" -Force }
}
Copy-Item "$quelle\installer\mst_exe_entpacken.py" "$ziel\installer\" -Force
if (Test-Path "$quelle\mods\_vorlage") { Copy-Item "$quelle\mods\_vorlage" "$ziel\mods\" -Recurse -Force }

# ---------------------------------------------------------------- 3. Python
$py = "$ziel\python\python.exe"
$pyw = "$ziel\python\pythonw.exe"
if (-not (Test-Path $pyw)) {
    Write-Host "Lade Python $PY_VERSION von python.org (ca. 11 MB) ..."
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $zip = Join-Path $env:TEMP "python-$PY_VERSION-embed-amd64.zip"
    try {
        Invoke-WebRequest -Uri $PY_URL -OutFile $zip -UseBasicParsing
    } catch {
        Abbruch "Download fehlgeschlagen: $($_.Exception.Message). Internetverbindung pruefen."
    }
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
    if ($hash -ne $PY_SHA256) {
        Remove-Item $zip -Force
        Abbruch "Pruefsumme des Python-Downloads stimmt nicht (erwartet $PY_SHA256, erhalten $hash)."
    }
    Expand-Archive -Path $zip -DestinationPath "$ziel\python" -Force
    Remove-Item $zip -Force
}

# ---------------------------------------------------------------- 4. App entpacken + Konfiguration
Write-Host "Entpacke die Lernapp (dauert einen Moment) ..."
& $py "$ziel\MSTModloader.py" --einrichten --app "$ziel\app" --python $pyw --app-exe $exe
if ($LASTEXITCODE -ne 0) { Abbruch "Einrichten fehlgeschlagen (siehe Meldungen oben)." }

# ---------------------------------------------------------------- 5. Verknuepfungen
$shell = New-Object -ComObject WScript.Shell
$startmenue = Join-Path ([Environment]::GetFolderPath("Programs")) "MST Lernapp Mods"
New-Item -ItemType Directory -Force -Path $startmenue | Out-Null

function Verknuepfung($pfad, $ziel_exe, $argumente, $icon) {
    $lnk = $shell.CreateShortcut($pfad)
    $lnk.TargetPath = $ziel_exe
    $lnk.Arguments = $argumente
    $lnk.WorkingDirectory = $ziel
    if ($icon) { $lnk.IconLocation = $icon }
    $lnk.Save()
}
$icon = "$exe,0"
$start = "`"$ziel\MSTModloader.py`""
Verknuepfung (Join-Path ([Environment]::GetFolderPath("Desktop")) "MST Lernapp (Mods).lnk") $pyw $start $icon
Verknuepfung "$startmenue\MST Lernapp (Mods).lnk" $pyw $start $icon
Verknuepfung "$startmenue\MST Lernapp (ohne Mods).lnk" $pyw "$start --ohne-mods" $icon
Verknuepfung "$startmenue\MSTModloader ein-aus.lnk" $pyw "$start --loader umschalten" $icon
Verknuepfung "$startmenue\Mod-Ordner oeffnen.lnk" "$env:WINDIR\explorer.exe" "`"$ziel`"" $null

Write-Host ""
Write-Host "Fertig." -ForegroundColor Green
# [char]0xFC = ue-Umlaut: das Skript selbst bleibt reiner ASCII-Text
Write-Host "MSTModloader nach $ziel installiert, bitte f$([char]0xFC)ge deine Mods in $ziel\mods ein."
Write-Host "  Start:      Desktop / Startmenue -> 'MST Lernapp (Mods)'"
Write-Host "  Status:     `"$py`" `"$ziel\MSTModloader.py`" --mods"
