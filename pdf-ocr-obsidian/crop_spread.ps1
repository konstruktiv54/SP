<#
.SYNOPSIS
  Вырезка рисунка из скана-разворота (страница PDF = две печатные страницы) в PNG 300 dpi.
.DESCRIPTION
  Координаты — в пикселях половины разворота, как её показывает Read из qwen_draft.ps1 -Spread
  (page-NNN-L.png / -R.png при -SrcDpi, по умолчанию 250). Правая половина сдвигается на половину ширины.
  -Blank "x0,y0,x1,y1;…" — забелить участки (в тех же координатах), напр. подпись, попавшую в рамку рисунка.
  После вырезки — обязательно Read готового PNG.
.EXAMPLE
  pwsh -NoProfile -File "$HOME\.claude\skills\pdf-ocr-obsidian\crop_spread.ps1" -Pdf <pdf> -Page 5 -Side L -Out "<папка>\images\Чертеж 3.png" -Box 160,555,1215,1495 -Blank "845,1285,1215,1495"
#>
param(
  [Parameter(Mandatory)] [string]$Pdf,
  [Parameter(Mandatory)] [int]$Page,
  [Parameter(Mandatory)] [ValidateSet('L', 'R')] [string]$Side,
  [Parameter(Mandatory)] [string]$Out,
  [Parameter(Mandatory)] [int[]]$Box,
  [string]$Blank = '',
  [int]$SrcDpi = 250,
  [int]$Dpi = 300
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$k = $Dpi / $SrcDpi
$tmp = Join-Path $env:TEMP ("crop_spread_{0}_{1}" -f $Page, $Dpi)
if (-not (Test-Path "$tmp.png")) { & pdftoppm -f $Page -l $Page -r $Dpi -png -singlefile $Pdf $tmp 2>$null }
$bmp = [Drawing.Bitmap]::FromFile("$tmp.png")
$off = if ($Side -eq 'R') { [int]($bmp.Width / 2) } else { 0 }
$sc = { param($v) [int][math]::Round($v * $k) }
$rect = [Drawing.Rectangle]::new($off + (& $sc $Box[0]), (& $sc $Box[1]), (& $sc ($Box[2] - $Box[0])), (& $sc ($Box[3] - $Box[1])))
$part = $bmp.Clone($rect, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
$bmp.Dispose()
if ($Blank) {
  $g = [Drawing.Graphics]::FromImage($part)
  foreach ($b in $Blank.Split(';')) {
    $c = $b.Split(',') | ForEach-Object { [int]$_ }
    $g.FillRectangle([Drawing.Brushes]::White, (& $sc ($c[0] - $Box[0])), (& $sc ($c[1] - $Box[1])), (& $sc ($c[2] - $c[0])), (& $sc ($c[3] - $c[1])))
  }
  $g.Dispose()
}
$part.SetResolution($Dpi, $Dpi)
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$part.Save($Out, [Drawing.Imaging.ImageFormat]::Png)
"{0}: {1}x{2}" -f (Split-Path $Out -Leaf), $part.Width, $part.Height
$part.Dispose()
