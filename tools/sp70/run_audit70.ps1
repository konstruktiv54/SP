$ErrorActionPreference = 'Stop'
$pdf = 'D:\_Библиотека\СНиП\СП70 оригинал\СП70.13330.2012 Несущие и ограждающие конструкции.pdf'
$dir = 'D:\CloudDisk\Документы\ObsidianVault\Нормативы\СП 70.13330.2012 (издание 2013)'
$out = Join-Path $env:TEMP 'codex_audit\sp70'; New-Item -ItemType Directory -Force $out | Out-Null
$script = "$HOME\.claude\skills\pdf-ocr-obsidian\codex_audit.ps1"
$jobs = @()
for ($a = 1; $a -le 191; $a += 10) {
  $b = $a + 9
  $name = 'СП 70 стр. {0:D3}–{1:D3}.md' -f $a, $b
  $rep = Join-Path $out ('sp70_{0:D3}-{1:D3}.md' -f $a, $b)
  if ((Test-Path $rep) -and (Get-Item $rep).Length -gt 200) { continue }
  while (@($jobs | Where-Object State -eq 'Running').Count -ge 5) { Start-Sleep 5 }
  $jobs += Start-Job -ScriptBlock { param($s,$p,$m,$f,$l,$o)
    & pwsh -NoProfile -File $s -Pdf $p -Md $m -FirstPage $f -LastPage $l -Rules 'D:\C_All\SP\CLAUDE.md' -Out $o 2>&1 | Select-Object -Last 5
  } -ArgumentList $script, $pdf, (Join-Path $dir $name), $a, $b, $rep
  Write-Host "start $a-$b $(Get-Date -f HH:mm:ss)"
  Start-Sleep 4
}
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { Receive-Job $j }
Get-ChildItem $out | Select-Object Name, Length | Format-Table -AutoSize
