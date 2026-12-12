#!/usr/bin/env bash
# Скачивает открытые источники в .cache/ (нужен интернет к GitHub).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .cache
fetch() { # repo dir
  if [ -d ".cache/$2/.git" ]; then git -C ".cache/$2" pull -q --depth 1; else GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 "https://github.com/$1" ".cache/$2"; fi
  echo "$2 @ $(git -C .cache/$2 rev-parse --short HEAD)"
}
fetch vehiclesdb/vehiclesdb vehiclesdb
fetch GetTechAPI/TechAPI techapi
