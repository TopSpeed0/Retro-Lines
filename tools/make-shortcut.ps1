# Put a Retro Lines shortcut on the Desktop.
#   .\tools\make-shortcut.ps1
#   .\tools\make-shortcut.ps1 -Source https://github.com/TopSpeed0/Retro-Lines/archive/refs/heads/main.zip
param(
    [string]$Source,
    [string]$Name = "Retro Lines",
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
if (-not $Source) { $Source = $repo }

$desktop = [Environment]::GetFolderPath("Desktop")
$link = Join-Path $desktop "$Name.lnk"

if ($Remove) {
    if (Test-Path $link) { Remove-Item $link; Write-Output "removed $link" }
    else { Write-Output "nothing at $link" }
    return
}

# uvw is uv without a console window, so the game opens on its own with nothing behind it.
$uvw = Get-Command uvw -ErrorAction SilentlyContinue
if (-not $uvw) {
    foreach ($candidate in @("$env:USERPROFILE\.local\bin\uvw.exe",
                             "$env:LOCALAPPDATA\Microsoft\WinGet\Links\uvw.exe")) {
        if (Test-Path $candidate) { $uvw = $candidate; break }
    }
} else { $uvw = $uvw.Source }
if (-not $uvw) { throw "uvw.exe not found - install uv first: winget install --id=astral-sh.uv -e" }

$icon = Join-Path $repo "retro-lines.ico"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = "$uvw"
$shortcut.Arguments = "tool run --from `"$Source`" retro-lines"
$shortcut.WorkingDirectory = $repo
$shortcut.Description = "Retro Lines - close the lines"
if (Test-Path $icon) { $shortcut.IconLocation = "$icon,0" }
$shortcut.Save()

Write-Output "created $link"
Write-Output "  runs : $uvw $($shortcut.Arguments)"
Write-Output "  icon : $icon"
