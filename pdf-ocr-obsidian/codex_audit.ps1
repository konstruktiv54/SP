<#
.SYNOPSIS
  Независимый аудит оцифровки норматива моделью Codex: Markdown против растров страниц PDF.

.DESCRIPTION
  Рендерит страницы PDF (pdftoppm) и текстовый слой (pdftotext) во временный каталог, передаёт растры
  Codex как изображения (-i) вместе с путём к проверяемому .md и просит перечислить расхождения.
  Codex ничего не исправляет: песочница read-only, сеть для его команд закрыта, подтверждений нет,
  сессия не сохраняется, ~/.codex/config.toml не читается (MCP и плагины в вызов не попадают).
  Ответ — таблица расхождений в файле -Out. Каждое замечание затем проверяется по растру (навык, раздел «Аудит»).
  Нужен Codex CLI («npm install -g @openai/codex», «codex login»); расход — лимит тарифа ChatGPT.

.PARAMETER Pdf        исходный PDF (только чтение)
.PARAMETER Md         проверяемый Markdown-файл
.PARAMETER FirstPage  первая страница PDF диапазона
.PARAMETER LastPage   последняя страница PDF диапазона (не больше 10 страниц за вызов)
.PARAMETER Out        файл для отчёта; по умолчанию — %TEMP%\codex_audit\<имя md>_<время>.md
.PARAMETER Dpi        разрешение растров (по умолчанию 200)
.PARAMETER Model      модель Codex; по умолчанию — модель Codex CLI по умолчанию
.PARAMETER Rules      файл правил оформления проекта (обычно его CLAUDE.md): принятые там условности
                      (шапка таблицы при продолжении, навигационные ссылки и т. п.) аудитор не считает расхождением

.EXAMPLE
  pwsh -File codex_audit.ps1 -Pdf 'D:\_Библиотека\СНиП\СП 16.13330.2017 ... .pdf' -Md '.\Страницы 011–020.md' -FirstPage 11 -LastPage 20
#>
param(
  [Parameter(Mandatory)] [string]$Pdf,
  [Parameter(Mandatory)] [string]$Md,
  [Parameter(Mandatory)] [int]$FirstPage,
  [Parameter(Mandatory)] [int]$LastPage,
  [string]$Out,
  [int]$Dpi = 200,
  [string]$Model,
  [string]$Rules
)
$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8
[Console]::OutputEncoding = $utf8

if ($LastPage -lt $FirstPage) { throw 'LastPage меньше FirstPage' }
if ($LastPage - $FirstPage + 1 -gt 10) { throw 'Не больше 10 страниц за вызов: разбить диапазон' }
$Pdf = (Resolve-Path -LiteralPath $Pdf).ProviderPath   # .Path у сетевого пути — «Microsoft.PowerShell.Core\FileSystem::\\…»
$Md  = (Resolve-Path -LiteralPath $Md).ProviderPath
foreach ($t in 'pdftoppm', 'pdftotext') { if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { throw "$t не найден в PATH (MiKTeX / Poppler)" } }
$codex = (Get-Command codex -ErrorAction SilentlyContinue).Source
if (-not $codex) { $codex = Join-Path $env:APPDATA 'npm\codex.cmd' }
if (-not (Test-Path $codex)) { throw 'Codex CLI не найден: «npm install -g @openai/codex», затем «codex login»' }

$stamp = (Get-Date -Format 'yyyy-MM-dd_HHmmss') + "_$PID"   # PID: параллельные вызовы в одну секунду не делят каталог
$work  = Join-Path $env:TEMP "codex_audit\$stamp"
New-Item -ItemType Directory -Force $work | Out-Null
if (-not $Out) { $Out = Join-Path (Split-Path $work) ("{0}_{1}.md" -f [IO.Path]::GetFileNameWithoutExtension($Md), $stamp) }
$Out = [IO.Path]::GetFullPath($Out)
$pdfInfo = Get-Item -LiteralPath $Pdf; $pdfBefore = "$($pdfInfo.Length)|$($pdfInfo.LastWriteTimeUtc.Ticks)"

& pdftoppm -f $FirstPage -l $LastPage -png -r $Dpi $Pdf (Join-Path $work 'page')
if ($LASTEXITCODE -ne 0) { throw "pdftoppm: код $LASTEXITCODE" }
& pdftotext -f $FirstPage -l $LastPage -layout -enc UTF-8 $Pdf (Join-Path $work 'text_layer.txt')
$pngs = Get-ChildItem $work -Filter 'page-*.png' | Sort-Object { [int]($_.BaseName -replace '\D', '') }
if ($pngs.Count -ne ($LastPage - $FirstPage + 1)) { throw "растров $($pngs.Count), ожидалось $($LastPage - $FirstPage + 1)" }

$rulesLine = if ($Rules) {
  "Правила оформления проекта: $((Resolve-Path -LiteralPath $Rules).Path) — прочитай раздел о структуре и оформлении. " +
  'Условности, предписанные там (шапка и заголовок продолжения таблицы, ссылки на страницы PDF, YAML-шапка, LaTeX, ' +
  'вынос примечаний под таблицу и т. п.), расхождением не считай; нарушение этих правил — считай.'
} else { 'Правила оформления проекта не заданы: навигационные ссылки на страницы PDF и YAML-шапку расхождением не считай.' }
$imgList = ($pngs | ForEach-Object { "- $($_.Name) — страница PDF $([int]($_.BaseName -replace '\D', ''))" }) -join "`n"
$prompt = @"
Ты — независимый аудитор оцифровки нормативного документа. Ничего не исправляй и не создавай файлов: только отчёт в ответе.

Проверяемый Markdown (UTF-8): $Md
Он должен дословно передавать страницы PDF $FirstPage–$LastPage. Приложены растры этих страниц (главный источник истины):
$imgList
Текстовый слой PDF (черновик, теряет греческие буквы и индексы): $(Join-Path $work 'text_layer.txt')
$rulesLine
Расхождения по существу (текст, числа, формулы, знаки) отделяй от оформления (курсив, жирный, разметка): в столбце «Тип» начинай с «суть:» или «оформление:».

Сверь Markdown с растрами постранично. Ищи:
- пропущенный, лишний, переставленный или изменённый текст; номера пунктов;
- формулы (LaTeX): буквы, индексы, степени, дроби, скобки, знаки, номер \tag{};
- числа, десятичные запятые, единицы, знаки ≤ ≥ ± −;
- таблицы: каждая строка и столбец, объединённые ячейки, примечания, продолжения;
- подписи рисунков, пометки изменений «(Измененная редакция, Изм. № …)»;
- артефакты: �, латиница вместо кириллицы, пропавшие символы перед «=» и «<».
Опечатки самого оригинала не считай ошибкой Markdown, если в Markdown они сохранены и отмечены «Примечание к сверке».

Ответ — Markdown:
1. Таблица | Стр. PDF | Место (пункт / таблица / формула) | В Markdown | На растре | Тип | Уверенность (высокая/средняя/низкая) |.
2. Список страниц, проверенных без замечаний.
3. Что не удалось проверить и почему.
Цитируй точно; если не уверен в чтении растра — укажи уверенность «низкая», не угадывай.
"@

$args_ = @()
foreach ($p in $pngs) { $args_ += @('-i', $p.FullName) }
$args_ += @('-C', $work, '-s', 'read-only', '-c', 'approval_policy="never"', '-c', 'windows.sandbox="unelevated"',
            '--ignore-user-config', '--skip-git-repo-check', '--ephemeral', '-o', $Out)
if ($Model) { $args_ += @('-m', $Model) }
$args_ += '-'

$log = [IO.Path]::ChangeExtension($Out, '.log')
$t0 = Get-Date
$prompt | & $codex exec @args_ 2>&1 | ForEach-Object { "$_" } | Out-File -FilePath $log -Encoding utf8
$code = $LASTEXITCODE

$pdfInfo = Get-Item -LiteralPath $Pdf; $pdfAfter = "$($pdfInfo.Length)|$($pdfInfo.LastWriteTimeUtc.Ticks)"
"Codex: код {0}, {1:N0} с, страницы {2}–{3}" -f $code, ((Get-Date) - $t0).TotalSeconds, $FirstPage, $LastPage
"Отчёт: $Out"
"Журнал: $log"
"Растры: $work"
if ($pdfBefore -ne $pdfAfter) { 'ВНИМАНИЕ: исходный PDF изменился за время вызова' } else { 'Исходный PDF не изменился' }
if ($code -ne 0) { 'Хвост журнала:'; Get-Content $log -Tail 15 }
if ($code -ne 0 -or -not (Test-Path $Out)) { exit 1 }
