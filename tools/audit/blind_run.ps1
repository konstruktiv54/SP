<#
.SYNOPSIS
  Слепая расшифровка формул: Codex по половинам страниц (300 dpi), не видя Markdown, выписывает все обозначения в JSONL.
  Затем: python -X utf8 -I tools\cmp_math.py <Work>\jsonl <md-файлы> — каждое расхождение проверяется по растру.
.DESCRIPTION
  Готовые (непустые) группы пропускаются: после исчерпания лимита Codex запустить ту же команду ещё раз.
  Codex берёт печатный номер страницы вместо номера PDF; -Offset (номер PDF минус печатный) возвращает номер PDF.
  -Work — во временной папке, не в проекте. Листы А4 книжные (координаты вырезки заданы под них).
.EXAMPLE
  pwsh -File tools\audit\blind_run.ps1 -Pdf 'D:\_Библиотека\СНиП\СП 63.pdf' -First 10 -Last 152 -Offset 9 -Work "$env:TEMP\sp63blind"
#>
param([Parameter(Mandatory)][string]$Pdf, [Parameter(Mandatory)][int]$First, [Parameter(Mandatory)][int]$Last,
      [Parameter(Mandatory)][string]$Work, [int]$Offset = 0, [int]$Group = 8, [int]$Parallel = 3,
      [switch]$Spread, [switch]$Landscape, [string]$PromptFile = "$PSScriptRoot\blind_prompt.txt")
# -Spread: скан разворотов (альбомный лист A4): половины — левая (_1) и правая (_2); -PromptFile — промпт с этой оговоркой.
# Свой промпт должен требовать в "p" номер из имени картинки, иначе -Offset не поможет (на развороте два печатных номера).
# -Landscape: альбомный лист A4 (СП 16) — верхняя и нижняя половины во всю ширину.
$halves = if ($Spread) { @(1, 0, 0, 1790, 2480), @(2, 1718, 0, 1790, 2480) }
  elseif ($Landscape) { @(1, 0, 0, 3508, 1300), @(2, 0, 1180, 3508, 1300) }
  else { @(1, 0, 0, 2480, 1860), @(2, 0, 1650, 2480, 1860) }
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Work, "$Work\raw", "$Work\jsonl" | Out-Null
$groups = for ($a = $First; $a -le $Last; $a += $Group) { [pscustomobject]@{ A = $a; B = [math]::Min($a + $Group - 1, $Last); N = 'g{0:d3}' -f $a } }
foreach ($g in $groups) {
  $d = "$Work\$($g.N)"; New-Item -ItemType Directory -Force $d | Out-Null
  foreach ($p in $g.A..$g.B) {
    foreach ($h in $halves) {
      $o = '{0}\p{1:d3}_{2}' -f $d, $p, $h[0]
      if (-not (Test-Path "$o.png")) { & pdftoppm -f $p -l $p -r 300 -gray -png -singlefile -x $h[1] -y $h[2] -W $h[3] -H $h[4] $Pdf $o 2>$null }
      if (-not (Test-Path "$o.png")) { throw "нет растра $o.png" }
    }
  }
}
$root = $PSScriptRoot
$groups | Where-Object { $f = Get-Item "$Work\raw\$($_.N).jsonl" -ErrorAction Ignore; (-not $f) -or ($f.Length -eq 0) } |
  ForEach-Object -ThrottleLimit $Parallel -Parallel {
    & pwsh -NoProfile -File "$using:root\codex_run.ps1" -Work "$using:Work\$($_.N)" -PromptFile $using:PromptFile -Out "$using:Work\raw\$($_.N).jsonl" -Images }
foreach ($g in $groups) {
  $r = "$Work\raw\$($g.N).jsonl"
  if (-not (Test-Path $r) -or (Get-Item $r).Length -eq 0) { "$($g.N): ПУСТО — повторить запуск (лимит Codex? см. $r.log)"; continue }
  $rows = [IO.File]::ReadAllLines($r) | Where-Object { $_.Trim().StartsWith('{') }
  $pages = $rows | ForEach-Object { if ($_ -match '"p"\s*:\s*(\d+)') { [int]$Matches[1] } }
  # печатные номера, если хотя бы один меньше первой страницы группы
  $add = if ($Offset -and ($pages | Measure-Object -Minimum).Minimum -lt $g.A) { $Offset } else { 0 }
  $out = $rows | ForEach-Object { [regex]::Replace($_, '("p"\s*:\s*)(\d+)', { param($m) $m.Groups[1].Value + ([int]$m.Groups[2].Value + $add) }) }
  [IO.File]::WriteAllLines("$Work\jsonl\$($g.N).jsonl", [string[]]$out, [Text.UTF8Encoding]::new($false))
  "$($g.N): стр. $($g.A)–$($g.B), строк $($rows.Count), сдвиг $add"
}
