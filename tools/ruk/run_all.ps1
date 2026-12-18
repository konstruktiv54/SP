param([int[]]$Starts)
$S = $PSScriptRoot; $D = Join-Path $env:TEMP "ruk_drafts"
New-Item -ItemType Directory -Force $D | Out-Null
foreach ($a in $Starts) {
  $b = [Math]::Min($a + 9, 153)
  $out = "$D\Руководство сваи стр. {0:000}–{1:000}.md" -f $a, $b
  if (Test-Path -LiteralPath $out) { "пропуск $a–$b (есть)"; continue }
  try { & "$S\run_draft.ps1" -First $a -Last $b -Out $out } catch { "ОШИБКА $a–${b}: $($_.Exception.Message)" }
  Start-Sleep -Seconds 2
}
