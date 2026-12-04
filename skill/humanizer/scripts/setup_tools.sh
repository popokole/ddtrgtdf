#!/usr/bin/env bash
# Ставит всё, что нужно навыку «Хьюманайзер»: 7 репозиториев с GitHub и библиотеки Python.
# Запуск: bash setup_tools.sh [папка_для_репозиториев]   (по умолчанию ./repos)
# Нужны: git, python3 (3.12+ для aiw-ru), pip; для tuwulalo — node; для проверки страниц — LibreOffice; для .md — pandoc.
set -euo pipefail
DEST="${1:-./repos}"
mkdir -p "$DEST"
REPOS=(
  uniqaiapp/deslop-ru
  ilyautov/humanizer-ru
  ormeilu/avoid-ai-writing-russian
  Vladimir-Human/humanizer-ru
  smixs/humanizer-ru
  tuwulalo/ai-slop-cleaner-en-ru
  OrierPazzle/antiplagiat_human
)
for r in "${REPOS[@]}"; do
  d="$DEST/$(echo "$r" | tr '/' '_')"
  if [ -d "$d" ]; then echo "есть: $r"; else git clone -q --depth 1 "https://github.com/$r.git" "$d" && echo "скачан: $r"; fi
done
python3 -m pip install -q python-docx pymupdf pymorphy3 pymorphy3-dicts-ru razdel
python3 -m pip install -q "$DEST/ormeilu_avoid-ai-writing-russian"   # детектор aiw-ru (команда aiw-ru)
echo "готово. Проверка: aiw-ru --version"
aiw-ru --version || true
