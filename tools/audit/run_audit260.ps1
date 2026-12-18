param([int]$From = 41, [int]$To = 61)
# Аудит Codex СП 260 постранично (файлы по 10 стр.); готовые отчёты пропускаются.
# Запуск: pwsh -NoProfile -File tools\audit\run_audit260.ps1 -From 41 -To 61
$ErrorActionPreference = 'Stop'
$pdf = 'D:\_Библиотека\СНиП\СП 260.1325800.2023- Конструкции ЛСТК.pdf'
$dir = 'D:\CloudDisk\Документы\ObsidianVault\Нормативы\СП 260.1325800.2023 (издание 2023)'
$out = Join-Path $env:TEMP 'codex_audit\sp260'; New-Item -ItemType Directory -Force $out | Out-Null
$script = "$HOME\.claude\skills\pdf-ocr-obsidian\codex_audit.ps1"
$jobs = @()
for ($a = $From; $a -le $To; $a += 10) {
  $b = $a + 9
  $name = 'СП 260 стр. {0:D3}–{1:D3}.md' -f $a, $b
  $rep = Join-Path $out ('sp260_{0:D3}-{1:D3}.md' -f $a, $b)
  if ((Test-Path $rep) -and (Get-Item $rep).Length -gt 200) { continue }
  $jobs += Start-Job -ScriptBlock { param($s,$p,$m,$f,$l,$o)
    & pwsh -NoProfile -File $s -Pdf $p -Md $m -FirstPage $f -LastPage $l -Rules 'D:\C_All\SP\CLAUDE.md' -Out $o 2>&1 | Select-Object -Last 5
  } -ArgumentList $script, $pdf, (Join-Path $dir $name), $a, $b, $rep
  Write-Host "start $a-$b $(Get-Date -f HH:mm:ss)"
  Start-Sleep 4
}
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { Receive-Job $j }
Get-ChildItem $out | Select-Object Name, Length | Format-Table -AutoSize
