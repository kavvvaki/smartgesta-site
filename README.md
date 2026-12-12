# TECH ATLAS (рабочее имя)

Международная платформа о технике: каталог моделей и модификаций, новинки, новости, сравнение, «Где купить»,
цены по странам и автоматическая медиафабрика.

- План проекта: https://claude.ai/artifact/Q8EGgvpqUgzythR97utEvR
- Текущее состояние: [docs/STATUS.md](docs/STATUS.md)
- Правила для Claude: [CLAUDE.md](CLAUDE.md)

## Быстрый старт
```bash
docker compose up -d db
tools/fetch_sources.sh
pip install -r pipeline/requirements.txt
python pipeline/run_import.py
pytest -q pipeline/tests
```

## Данные и атрибуция
Data from TechAPI (CC BY-SA 4.0) — https://github.com/GetTechAPI/TechAPI ·
VehiclesDB (CC BY 4.0) — https://github.com/vehiclesdb/vehiclesdb
