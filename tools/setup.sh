#!/usr/bin/env bash
# Ставит тяжёлые инструменты медиафабрики в .tools/ (не коммитятся). Версии закреплены коммитами из .claude/skills/THIRD_PARTY.md.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .tools
clone() { [ -d ".tools/$2" ] || GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 "https://github.com/$1" ".tools/$2"; echo "$2 ok"; }

# Python-зависимости импорта
python3 -m pip install -q -r pipeline/requirements.txt

# HyperFrames CLI (Apache-2.0): видео из HTML. Нужны Node 22+, FFmpeg, Chromium (ставится Playwright).
npm i -g hyperframes >/dev/null && echo "hyperframes $(hyperframes --version 2>/dev/null || echo installed)"

# earshot (MIT): звуки и проверка звука. Пакет earshot на PyPI — чужой, ставим из GitHub.
python3 -m pip install -q "earshot @ git+https://github.com/Leonxlnx/earshot" && echo "earshot ok"

# Библиотека стилей Lemo-Opuscar (код MIT, описания стилей CC BY-NC с разрешением на собственные фильмы)
clone lemomo-ai/lemo-opuscar lemo-opuscar

# OpenMontage (AGPL-3.0): только как внешний инструмент, код не смешиваем с продуктом
clone calesthio/OpenMontage openmontage

# sfx-skill: библиотека реальных записей (~2.9 ГБ) скачивается только по запросу самим навыком
echo "готово"
