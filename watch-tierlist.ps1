$ErrorActionPreference = "Stop"

$scriptFolder = Split-Path -Parent $MyInvocation.MyCommand.Path
$exportScript = Join-Path $scriptFolder "export-tierlist.py"
$botDatabase = "C:\Users\OhMar\Documents\Codex\2026-05-09\build-me-a-discord-bot-for\data\astral-tiers.sqlite"
$botWal = "$botDatabase-wal"

function Find-Python {
  $bundledPython = "C:\Users\OhMar\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
  if (Test-Path $bundledPython) {
    return $bundledPython
  }

  $commands = @("python", "py")
  foreach ($command in $commands) {
    $found = Get-Command $command -ErrorAction SilentlyContinue
    if ($found) {
      return $command
    }
  }
  throw "Python was not found. Install Python or ask Codex to export the tierlist manually."
}

$python = Find-Python
Write-Host "Watching Astral Tiers bot database."
Write-Host "Leave this window open while your bot is running."
Write-Host "The website export refreshes every 30 seconds."

while ($true) {
  & $python $exportScript
  Start-Sleep -Seconds 30
}
