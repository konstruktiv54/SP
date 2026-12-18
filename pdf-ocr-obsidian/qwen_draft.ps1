<#
.SYNOPSIS
  Черновик оцифровки страниц PDF в Markdown моделью Qwen (QwenCloud, OpenAI-совместимый API).

.DESCRIPTION
  Для каждой страницы: растр (pdftoppm) + текстовый слой (pdftotext) → модель с распознаванием изображений →
  Markdown страницы по правилам проекта. Страницы идут последовательно: хвост предыдущей передаётся модели,
  чтобы продолжения таблиц и абзацев оформлялись верно. Результат — ЧЕРНОВИК (-Out, по умолчанию во временной папке):
  он не кладётся в папку документа, пока Claude не сверит его по растрам.
  Ключ — переменная окружения (-ApiKeyEnv); в файлы и журнал не пишется.
  Рядом с черновиком — квитанция .json: модель, страницы, токены, время.

.PARAMETER Pdf          исходный PDF (только чтение)
.PARAMETER FirstPage    первая страница PDF
.PARAMETER LastPage     последняя страница PDF
.PARAMETER Designation  обозначение документа для YAML-шапки, напр. "СП 16.13330.2017"
.PARAMETER Title        заголовок # документа, напр. "СП 16.13330.2017 — Стальные конструкции"
.PARAMETER Edition      редакция для YAML-шапки
.PARAMETER Out          файл черновика; по умолчанию %TEMP%\qwen_draft\<обозначение>_<стр>.md
.PARAMETER Model        модель (умолчание qwen3-vl-plus)
.PARAMETER Spread       скан с разворотами: страница PDF режется пополам, левая и правая печатные страницы идут в модель отдельно
.PARAMETER NoThinking   enable_thinking=false (открытые модели Qwen с рассуждением, напр. qwen4-35b-a3b)
.PARAMETER Kind         что оцифровывается — для промпта (умолчание «российского нормативного документа (СП)»)
.PARAMETER ReceiptDir   папка квитанций; по умолчанию tools\receipts текущего каталога (проект SP), если она есть, иначе .\receipts
.PARAMETER Extra        дополнительные правила промпта для этого документа (добавляются в конец системного промпта)
.PARAMETER MaxTokens    max_tokens ответа (умолчание 8192); моделям, где рассуждение не отключается (glm-5.4), — больше, напр. 32000

.EXAMPLE
  pwsh -NoProfile -File "$HOME\.claude\skills\pdf-ocr-obsidian\qwen_draft.ps1" -Pdf 'D:\_Библиотека\СНиП\СП 16.13330.2017 Стальные конструкции (изм. 1-6).pdf' `
    -FirstPage 21 -LastPage 30 -Designation 'СП 16.13330.2017' -Title 'СП 16.13330.2017 — Стальные конструкции' `
    -Edition 'С изменениями 1–6 по исходному PDF'
#>
param(
  [Parameter(Mandatory)] [string]$Pdf,
  [Parameter(Mandatory)] [int]$FirstPage,
  [Parameter(Mandatory)] [int]$LastPage,
  [Parameter(Mandatory)] [string]$Designation,
  [Parameter(Mandatory)] [string]$Title,
  [Parameter(Mandatory)] [string]$Edition,
  [string]$Out,
  [string]$Model = 'qwen3-vl-plus',
  [string]$Endpoint = 'https://dashscope-intl.aliyuncs.com/compatible-mode/v1',
  [string]$ApiKeyEnv = 'DASHSCOPE_API_KEY',
  [int]$Dpi = 200,
  [switch]$Force,
  [switch]$Spread,
  [switch]$NoThinking,
  [string]$Kind = 'российского нормативного документа (СП)',
  [string]$ReceiptDir,
  [int]$MaxTokens = 8192,
  [string]$Extra
)
$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = $utf8

$key = [Environment]::GetEnvironmentVariable($ApiKeyEnv)
if ([string]::IsNullOrWhiteSpace($key)) { throw "Переменная окружения $ApiKeyEnv пуста" }
$Pdf = (Resolve-Path -LiteralPath $Pdf).Path
$stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
$work = Join-Path $env:TEMP "qwen_draft\$stamp"
New-Item -ItemType Directory -Force $work | Out-Null
if (-not $Out) { $Out = Join-Path (Split-Path $work) ("{0}_{1:000}-{2:000}_{3}.md" -f ($Designation -replace '[^\w.]', '_'), $FirstPage, $LastPage, $stamp) }
$Out = [IO.Path]::GetFullPath($Out)

# file:///-ссылка на PDF: каждый сегмент пути URL-кодируется (как в готовых файлах проекта)
$pdfUrl = 'file:///' + (($Pdf -split '\\' | ForEach-Object { if ($_ -match '^[A-Za-z]:$') { $_ } else { [Uri]::EscapeDataString($_) } }) -join '/')

$system = @'
Ты оцифровываешь страницу {{KIND}} в Markdown. Главный источник — изображение страницы.
Текстовый слой PDF приложен как подсказка: слова в нём верны, но греческие буквы, индексы, степени и символы формул в нём ПОТЕРЯНЫ.

Правила:
- Полная дословная транскрипция страницы, ничего не пропускать, не пересказывать, не исправлять опечатки оригинала.
- Колонтитулы и номера страниц не переносить. Ссылку на страницу PDF не писать — её добавит скрипт.
- Номер пункта в начале абзаца — жирным: **4.3.4** Текст… ; номер раздела — «## 5 Название», подраздела — «### 7.1 Название».
- Заголовок таблицы — отдельной строкой: **Таблица 7**; таблица — Markdown-таблица с шапкой. Объединённые по вертикали ячейки
  повторять в каждой строке. Примечания к таблице — обычными абзацами сразу под таблицей.
- Знаки повтора (" или «то же») в таблицах раскрывать словами из строки выше.
- Если таблица начинается не на этой странице (продолжение) — первой строкой **Таблица N (продолжение)** и повторить шапку.
- Формулы — LaTeX. Выключная формула с номером:
  $$
  \frac{N}{A_n R_y\gamma_c}\le1\tag{5}
  $$
  Обозначения в тексте и таблицах — $R_{wf}$, $\gamma_c$, $\lambda>60$. Десятичная запятая в формулах — 0{,}55. Вне формул — 0,55.
- \tag{N} — в той же строке, что формула; знаки препинания после выключной формулы (запятая, точка) не переносить.
- Экспликация после формулы: «где $N$ - продольная сила;» — каждое обозначение отдельным абзацем (пустая строка между),
  никогда не переносить строки двумя пробелами в конце.
- Дефис оригинала оставлять дефисом («$N$ - сила», «7.3.2-7.3.9»); не заменять на тире «—» или «–».
- Если текст говорит «по формуле», а формулы на изображении нет — ничего не дописывать, вставить строку
  [ФОРМУЛА ОТСУТСТВУЕТ В PDF].
- Пометки «(Измененная редакция, Изм. N 6).» переносить дословно, включая «N» или «№» как напечатано.
- Формулу переписывать ТОЧНО как напечатана, даже если рядом сноска «допущена опечатка» с исправленным видом:
  основная формула — с опечаткой (пропущенный символ, лишний корень и т.п.), исправленная — только в тексте сноски.
- Рисунок не описывать; на его месте строка [РИСУНОК: <подпись рисунка как напечатана>].
- Неразборчивое — [неразборчиво].
- Если абзац начат на предыдущей странице (см. хвост), продолжай его без повторения начала.
Ответ — только Markdown страницы, без пояснений и без обрамления ```.
'@
$system = $system.Replace('{{KIND}}', $Kind)
if ($Extra) { $system += "`n`nОсобенности этого документа:`n$Extra" }

# Механическая очистка ответа модели под правила проекта (CLAUDE.md, «Структура и оформление»).
# Только безопасные замены формы; содержание не трогается — его правит Claude по растру.
function Format-Draft([string]$t) {
  $t = $t -replace "`r`n", "`n"
  $t = $t -replace '!\[[^\]]*\]\(https?://[^)]*\)', '[РИСУНОК]'                 # выдуманные картинки
  $t = $t -replace '(?m)^#{2,4}\s+(\d+(?:\.\d+){2,})\.?\s+', '**$1** '           # пункт 7.3.7 как заголовок → **7.3.7**
  $t = $t -replace '(?m)^\*\*(\d+(?:\.\d+){2,})\*\*\s*\.?\s*', '**$1** '
  $t = $t -replace '\\overline\{\\lambda\}', '\bar{\lambda}' -replace '\\overline\{([^{}]+)\}', '\bar{$1}'
  $t = $t -replace '\\dfrac', '\frac' -replace '\\mathrm\{([A-Za-z0-9,]+)\}', '$1'
  $t = $t -replace '\\tag\{([^}]+)\}\s*(?:\^\{?\*\}?|\*)', '\tag*{($1)*}'        # (10)* и \tag{57}*
  $t = $t -replace '\s*\n\s*\\tag', '\tag'                                        # \tag на строке формулы
  $t = $t -replace '\s*(?:\\[,;!]|\\quad)?\s*[,.;]\s*(\\tag)', '$1'                # знак препинания перед номером
  $t = $t -replace '(?m)[,.;]\s*$(?=\n\$\$)', ''                                  # знак препинания в конце формулы без номера
  $t = $t -replace ' +\n', "`n" -replace '(?<=\S)\n(?=(?:где |\$\\|\$[A-Za-z]|для |при ))', "`n`n"  # переносы двумя пробелами → абзацы
  $t = $t -replace '\s[—–]\s', ' - '                                              # тире → дефис оригинала
  $t = $t -replace '(?<=\d)[–—](?=\d)', '-'
  $t = $t -replace '(?m)^\* ', '\* '                                              # сноска, а не пункт списка
  $t = $t -replace '(?<=[а-яё])ó', 'о́' -replace '(?<=[а-яё])á', 'а́'             # латинская буква с ударением → кириллица
  $t = $t -replace '\$\s+(?=[,;.])', '$'                                          # пробел перед знаком после формулы
  $t = [regex]::Replace($t, '(\$[^$\n]+)\$\s*=\s*(\d+)(?:,(\d+))?', {               # «$\varphi$ =1» → «$\varphi=1$», «=0,8» → «=0{,}8»
    param($m) $n = $m.Groups[2].Value; if ($m.Groups[3].Success) { $n += '{,}' + $m.Groups[3].Value }; $m.Groups[1].Value + '=' + $n + '$' })
  $t = $t -replace '\n{3,}', "`n`n"
  return $t.Trim()
}

$receipt = [ordered]@{ model = $Model; endpoint = $Endpoint; pdf = $Pdf; pages = "$FirstPage-$LastPage"; started = (Get-Date).ToString('s'); perPage = @() }
$parts = [Collections.Generic.List[string]]::new()
$prevTail = ''
foreach ($p in $FirstPage..$LastPage) {
  $png = Join-Path $work ('page-{0:000}' -f $p)
  & pdftoppm -f $p -l $p -png -r $Dpi -singlefile $Pdf $png 2>$null
  $png += '.png'
  if (-not (Test-Path $png)) { throw "pdftoppm не создал растр страницы $p" }
  $txtFile = Join-Path $work ('page-{0:000}.txt' -f $p)
  & pdftotext -f $p -l $p -layout -enc UTF-8 $Pdf $txtFile
  $layer = [IO.File]::ReadAllText($txtFile, $utf8)
  $images = @($png)
  if ($Spread) {
    Add-Type -AssemblyName System.Drawing
    $bmp = [Drawing.Bitmap]::FromFile($png); $half = [int]($bmp.Width / 2); $images = @()
    foreach ($side in 'L', 'R') {
      $x0 = if ($side -eq 'L') { 0 } else { $half }
      $w = if ($side -eq 'L') { $half } else { $bmp.Width - $half }
      $part = $bmp.Clone([Drawing.Rectangle]::new($x0, 0, $w, $bmp.Height), $bmp.PixelFormat)
      $f = $png -replace '\.png$', "-$side.png"; $part.Save($f, [Drawing.Imaging.ImageFormat]::Png); $part.Dispose(); $images += $f
    }
    $bmp.Dispose()
  }
  if ([string]::IsNullOrWhiteSpace($layer)) { $layer = '(текстового слоя нет — скан, источник только изображение)' }
  $mdParts = @()
  foreach ($img in $images) {
  $side = if ($img -match '-([LR])\.png$') { @{ L = ' (левая половина разворота)'; R = ' (правая половина разворота)' }[$Matches[1]] } else { '' }
  $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($img))

  $user = "Страница PDF $p$side.`n`nХвост предыдущей страницы (для связности, не повторять):`n$prevTail`n`nТекстовый слой этой страницы:`n$layer"
  $req = [ordered]@{
    model = $Model; temperature = 0; max_tokens = $MaxTokens
    messages = @(
      @{ role = 'system'; content = $system },
      @{ role = 'user'; content = @(
          @{ type = 'image_url'; image_url = @{ url = "data:image/png;base64,$b64" } },
          @{ type = 'text'; text = $user }) }
    )
  }
  if ($NoThinking) { $req.enable_thinking = $false }
  $body = $req | ConvertTo-Json -Depth 8 -Compress

  $t0 = Get-Date
  $resp = $null
  foreach ($try in 1..2) {
    try {
      $resp = Invoke-RestMethod -Method Post -Uri ($Endpoint.TrimEnd('/') + '/chat/completions') -TimeoutSec 300 `
        -Headers @{ Authorization = "Bearer $key" } -ContentType 'application/json; charset=utf-8' -Body $utf8.GetBytes($body)
      break
    } catch { if ($try -eq 2) { throw ("страница {0}: {1}" -f $p, ($_.Exception.Message.Replace($key, '<ключ скрыт>'))) } }
  }
  $md = $resp.choices[0].message.content.Trim()
  $md = $md -replace '^```(?:markdown)?\s*', '' -replace '\s*```$', ''
  $stem = [IO.Path]::GetFileNameWithoutExtension($img)
  [IO.File]::WriteAllText((Join-Path $work "$stem.raw.md"), $md, $utf8)
  $md = Format-Draft $md
  if ($md.Contains($key)) { throw "страница ${p}: в ответе модели есть ключ доступа" }
  [IO.File]::WriteAllText((Join-Path $work "$stem.md"), $md, $utf8)
  $mdParts += $md
  $prevTail = if ($md.Length -gt 1500) { $md.Substring($md.Length - 1500) } else { $md }
  $u = $resp.usage
  $receipt.perPage += [ordered]@{ page = "$p$side"; seconds = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1); prompt_tokens = $u.prompt_tokens; completion_tokens = $u.completion_tokens; finish = $resp.choices[0].finish_reason }
  "стр. {0}{5}: {1:N0} с, токены {2}/{3}, {4}" -f $p, ((Get-Date) - $t0).TotalSeconds, $u.prompt_tokens, $u.completion_tokens, $resp.choices[0].finish_reason, $side
  }
  $md = $mdParts -join "`n`n"
  $parts.Add("[Страница $p исходного PDF]($pdfUrl#page=$p)`n`n$md")
}

$head = @"
---
обозначение: "$Designation"
редакция: "$Edition"
первая_страница_pdf: $FirstPage
последняя_страница_pdf: $LastPage
---

# $Title

"@
if ((Test-Path -LiteralPath $Out) -and -not $Force) { throw "Файл уже существует: $Out (перезапись — ключ -Force)" }
$head = $head -replace '(?m)^последняя_страница_pdf: .*$', "`$0`nсверка: `"не выполнена — черновик $Model`"`nаудит: `"не выполнен`""
[IO.File]::WriteAllText($Out, $head + ($parts -join "`n`n") + "`n", $utf8)
$receipt.finished = (Get-Date).ToString('s')
$receipt.prompt_tokens = ($receipt.perPage | Measure-Object prompt_tokens -Sum).Sum
$receipt.completion_tokens = ($receipt.perPage | Measure-Object completion_tokens -Sum).Sum
$rcptDir = if ($ReceiptDir) { $ReceiptDir } elseif (Test-Path 'tools\receipts') { (Resolve-Path 'tools\receipts').Path } else { Join-Path (Get-Location) 'receipts' }
New-Item -ItemType Directory -Force $rcptDir | Out-Null
$rcpt = Join-Path $rcptDir ("{0}_{1:000}-{2:000}_{3}.json" -f ($Designation -replace '[^\w.]', '_'), $FirstPage, $LastPage, $Model)
$receipt | ConvertTo-Json -Depth 5 | Set-Content $rcpt -Encoding utf8
"Черновик: $Out"
"Квитанция: $rcpt"
"Растры и текстовый слой: $work"
