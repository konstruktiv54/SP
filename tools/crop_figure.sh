#!/usr/bin/env bash
# Вырезка рисунка из страницы PDF в PNG (300 dpi) по координатам, снятым с показа растра в Read.
# Запуск (Bash): bash tools/crop_figure.sh <pdf> <папка images> <стр.> "<имя без .png>" x0 y0 x1 y1 [множитель]
#   x0 y0 x1 y1 — углы рамки в пикселях показа Read; множитель — показ → 300 dpi:
#   книжная A4 (СП 20): растр 200 dpi 1654×2339 показан 1414×2000 → 1,755 (по умолчанию); альбомная (СП 16) — тоже 1,755.
# После вырезки — обязательно Read готового PNG: края рисунка (подписи осей, α=60° и т.п.) не должны быть срезаны.
PDF="$1"; DIR="$2"; PG="$3"; NAME="$4"; X0="$5"; Y0="$6"; X1="$7"; Y1="$8"; K="${9:-1.755}"
x=$(awk "BEGIN{printf \"%d\", $X0*$K}"); y=$(awk "BEGIN{printf \"%d\", $Y0*$K}")
w=$(awk "BEGIN{printf \"%d\", ($X1-$X0)*$K}"); h=$(awk "BEGIN{printf \"%d\", ($Y1-$Y0)*$K}")
pdftoppm -f "$PG" -l "$PG" -r 300 -x "$x" -y "$y" -W "$w" -H "$h" -png -singlefile "$PDF" "$DIR/$NAME" 2>/dev/null \
  && echo "$NAME.png: x=$x y=$y w=$w h=$h"
