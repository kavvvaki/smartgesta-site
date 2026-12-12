"""Справочники: лицензии, источники, категории, схемы характеристик.

Всё, что здесь описано, загружается в БД командой `python -m atlas.seed`.
Добавить категорию или характеристику = добавить строку сюда и перезапустить seed (он идемпотентен).
"""

BRAND_NAME = "TECH ATLAS"  # рабочее название; меняется в одном месте

LICENSES = [
    # code, name, commercial_ok, share_alike, attribution, api_resale_ok
    ("CC0", "Creative Commons Zero", True, False, None, True),
    ("CC-BY-4.0", "Creative Commons Attribution 4.0", True, False, "Указать автора и лицензию", True),
    ("CC-BY-SA-4.0", "Creative Commons Attribution-ShareAlike 4.0", True, True,
     "Указать автора; производная база под той же лицензией", False),
    ("ODbL-1.0", "Open Database License 1.0", True, True, "Указать источник; производная база под ODbL", False),
    ("US-PD", "Public domain (US government work)", True, False, None, True),
    ("OFFICIAL-TERMS", "Условия сайта производителя/регулятора", False, False, "Проверить условия сайта", False),
    ("UNVERIFIED", "Права не проверены", False, False, "Не публиковать до проверки", False),
]

SOURCES = [
    # code, name, url, kind, license, trust, notes
    ("vehiclesdb", "VehiclesDB", "https://github.com/vehiclesdb/vehiclesdb", "dataset", "CC-BY-4.0", "B",
     "Марки и модели, подтверждённые официальными регистрами 18 стран. Атрибуция: ATTRIBUTION.md"),
    ("techapi", "TechAPI", "https://github.com/GetTechAPI/TechAPI", "dataset", "CC-BY-SA-4.0", "D",
     "Data from TechAPI. Сборная база; флаг verified ставит источник, а не мы. Часть записей со сторонних сайтов."),
    ("excel-gpt", "Excel от GPT (GLOBAL_TECH_DATABASE V2)", "local:GLOBAL_TECH_DATABASE_FILLED_MODELS_V2.xlsx",
     "ai_hint", "UNVERIFIED", "E", "Только подсказка для поиска. Ничего не публикуется без подтверждения."),
]

# slug, parent, name_en, name_ru, url_segment
CATEGORIES = [
    ("transport", None, "Transport", "Транспорт", "transport"),
    ("cars", "transport", "Cars", "Легковые автомобили", "cars"),
    ("motorcycles", "transport", "Motorcycles", "Мотоциклы", "motorcycles"),
    ("mopeds-scooters", "transport", "Mopeds & scooters", "Мопеды и скутеры", "mopeds-scooters"),
    ("trucks", "transport", "Trucks", "Грузовики", "trucks"),
    ("vans", "transport", "Vans", "Фургоны", "vans"),
    ("buses", "transport", "Buses", "Автобусы", "buses"),
    ("e-bikes", "transport", "E-bikes", "Электровелосипеды", "e-bikes"),
    ("rail", "transport", "Rail vehicles", "Железнодорожная техника", "rail"),
    ("aviation", None, "Aviation", "Авиация", "aviation"),
    ("aircraft", "aviation", "Aircraft", "Самолёты", "aircraft"),
    ("helicopters", "aviation", "Helicopters", "Вертолёты", "helicopters"),
    ("aircraft-engines", "aviation", "Aircraft engines", "Авиационные двигатели", "aircraft-engines"),
    ("drones", "aviation", "Drones", "Беспилотники", "drones"),
    ("marine", None, "Marine", "Водный транспорт", "marine"),
    ("boats-yachts", "marine", "Boats & yachts", "Яхты и катера", "boats-yachts"),
    ("mobile", None, "Mobile devices", "Мобильные устройства", "mobile"),
    ("phones", "mobile", "Phones", "Телефоны и смартфоны", "phones"),
    ("tablets", "mobile", "Tablets", "Планшеты", "tablets"),
    ("smartwatches", "mobile", "Smartwatches", "Умные часы", "smartwatches"),
    ("fitness-trackers", "mobile", "Fitness trackers", "Фитнес-браслеты", "fitness-trackers"),
    ("pdas", "mobile", "PDAs", "КПК", "pdas"),
    ("e-readers", "mobile", "E-readers", "Электронные книги", "e-readers"),
    ("computing", None, "Computers & components", "Компьютеры и комплектующие", "computing"),
    ("laptops", "computing", "Laptops", "Ноутбуки", "laptops"),
    ("desktops", "computing", "Desktops & all-in-ones", "Настольные ПК и моноблоки", "desktops"),
    ("servers", "computing", "Servers", "Серверы", "servers"),
    ("monitors", "computing", "Monitors", "Мониторы", "monitors"),
    ("cpus", "computing", "Processors (CPU)", "Процессоры", "cpus"),
    ("gpus", "computing", "Graphics cards (GPU)", "Видеокарты", "gpus"),
    ("mobile-chips", "computing", "Mobile chips (SoC)", "Мобильные чипы (SoC)", "mobile-chips"),
    ("pc-components", "computing", "Storage, memory & boards", "Накопители, память, платы", "pc-components"),
    ("networking", "computing", "Networking", "Сетевое оборудование", "networking"),
    ("electronics", None, "Electronics", "Электроника", "electronics"),
    ("tvs", "electronics", "TVs", "Телевизоры", "tvs"),
    ("cameras", "electronics", "Cameras", "Фотокамеры", "cameras"),
    ("action-cameras", "electronics", "Action & 360 cameras", "Экшн- и 360-камеры", "action-cameras"),
    ("headphones", "electronics", "Headphones", "Наушники", "headphones"),
    ("appliances", None, "Home appliances", "Бытовая техника", "appliances"),
    ("home-appliances", "appliances", "Home appliances", "Бытовая техника", "home-appliances"),
    ("industrial", None, "Industrial & construction", "Промышленная и строительная техника", "industrial"),
    ("excavators", "industrial", "Excavators", "Экскаваторы", "excavators"),
    ("loaders", "industrial", "Loaders & dozers", "Погрузчики и бульдозеры", "loaders"),
    ("cranes", "industrial", "Cranes & lifting", "Краны и подъёмная техника", "cranes"),
    ("mining-trucks", "industrial", "Mining trucks", "Карьерные самосвалы", "mining-trucks"),
    ("compact-equipment", "industrial", "Compact equipment", "Компактная техника", "compact-equipment"),
    ("tractors", "industrial", "Tractors", "Тракторы", "tractors"),
    ("combines", "industrial", "Combine harvesters", "Комбайны", "combines"),
    ("3d-printers", "industrial", "3D printers", "3D-принтеры", "3d-printers"),
    ("power-tools", "industrial", "Power tools", "Электроинструменты", "power-tools"),
    ("robots", "industrial", "Robots", "Роботы", "robots"),
]

# Характеристики. (category_slug|None, key, type, unit, min, max, name_en, name_ru, group, is_key)
_MOBILE = [
    ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
    ("os", "text", None, None, None, "Operating system", "Операционная система", "software", True),
    ("soc", "text", None, None, None, "Chipset", "Чипсет", "performance", True),
    ("ram_gb", "number", "GB", 0.001, 64, "RAM", "Оперативная память", "performance", True),
    ("storage_options_gb", "list", "GB", None, None, "Storage options", "Варианты памяти", "performance", False),
    ("display_size_in", "number", "in", 0.5, 20, "Display size", "Диагональ экрана", "display", True),
    ("display_resolution", "text", None, None, None, "Display resolution", "Разрешение экрана", "display", False),
    ("display_type", "text", None, None, None, "Display type", "Тип экрана", "display", False),
    ("display_ppi", "integer", "ppi", 50, 1000, "Pixel density", "Плотность пикселей", "display", False),
    ("battery_mah", "integer", "mAh", 50, 30000, "Battery", "Батарея", "battery", True),
    ("charging_wired_w", "number", "W", 1, 300, "Wired charging", "Проводная зарядка", "battery", False),
    ("weight_g", "number", "g", 5, 2000, "Weight", "Масса", "body", False),
    ("ip_rating", "text", None, None, None, "Ingress protection", "Защита от воды и пыли", "body", False),
]
SPEC_DEFS = (
    [(c, *s) for c in ("phones", "tablets", "smartwatches", "pdas") for s in _MOBILE]
    + [("laptops", *s) for s in [
        ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
        ("os", "text", None, None, None, "Operating system", "Операционная система", "software", False),
        ("cpu_name", "text", None, None, None, "Processor", "Процессор", "performance", True),
        ("gpu_name", "text", None, None, None, "Graphics", "Видеокарта", "performance", True),
        ("ram_gb", "number", "GB", 0.001, 2048, "RAM", "Оперативная память", "performance", True),
        ("storage_gb", "number", "GB", 1, 65536, "Storage", "Накопитель", "performance", True),
        ("display_size_in", "number", "in", 7, 21, "Display size", "Диагональ экрана", "display", True),
        ("display_resolution", "text", None, None, None, "Display resolution", "Разрешение экрана", "display", False),
        ("weight_g", "number", "g", 300, 6000, "Weight", "Масса", "body", False),
    ]]
    + [("cpus", *s) for s in [
        ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
        ("segment", "text", None, None, None, "Segment", "Сегмент", "general", False),
        ("architecture", "text", None, None, None, "Architecture", "Архитектура", "general", False),
        ("socket", "text", None, None, None, "Socket", "Сокет", "general", False),
        ("process_node", "text", None, None, None, "Process", "Техпроцесс", "general", False),
        ("cores", "integer", None, 1, 512, "Cores", "Ядра", "performance", True),
        ("threads", "integer", None, 1, 1024, "Threads", "Потоки", "performance", True),
        ("base_clock_ghz", "number", "GHz", 0.0001, 7, "Base clock", "Базовая частота", "performance", True),
        ("boost_clock_ghz", "number", "GHz", 0.0001, 7.5, "Boost clock", "Турбо-частота", "performance", True),
        ("l3_cache_mb", "number", "MB", 0.001, 1536, "L3 cache", "Кэш L3", "performance", False),
        ("tdp_w", "number", "W", 0.1, 1000, "TDP", "TDP", "power", True),
        ("memory_support", "text", None, None, None, "Memory support", "Поддержка памяти", "general", False),
    ]]
    + [("gpus", *s) for s in [
        ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
        ("architecture", "text", None, None, None, "Architecture", "Архитектура", "general", False),
        ("memory_gb", "number", "GB", 0.001, 512, "Memory", "Видеопамять", "memory", True),
        ("memory_type", "text", None, None, None, "Memory type", "Тип памяти", "memory", True),
        ("memory_bus_bit", "integer", "bit", 8, 8192, "Memory bus", "Шина памяти", "memory", False),
        ("base_clock_mhz", "number", "MHz", 10, 4000, "Base clock", "Базовая частота", "performance", False),
        ("boost_clock_mhz", "number", "MHz", 10, 4500, "Boost clock", "Турбо-частота", "performance", True),
        ("fp32_tflops", "number", "TFLOPS", 0.0001, 500, "FP32 performance", "Производительность FP32", "performance", True),
        ("tdp_w", "number", "W", 1, 2000, "TDP", "TDP", "power", True),
        ("pcie_version", "text", None, None, None, "PCIe", "PCIe", "general", False),
    ]]
    + [("mobile-chips", *s) for s in [
        ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
        ("process_nm", "number", "nm", 1, 1000, "Process", "Техпроцесс", "general", True),
        ("cpu_config", "text", None, None, None, "CPU configuration", "Конфигурация CPU", "performance", True),
        ("gpu_name", "text", None, None, None, "GPU", "Графика", "performance", True),
        ("npu_tops", "number", "TOPS", 0.01, 500, "NPU", "Нейропроцессор", "performance", False),
        ("transistors_billion", "number", "bn", 0.0001, 500, "Transistors", "Транзисторы", "general", False),
    ]]
    + [("monitors", *s) for s in [
        ("release_date", "date", None, None, None, "Release date", "Дата выхода", "general", True),
        ("display_size_in", "number", "in", 7, 120, "Size", "Диагональ", "display", True),
        ("display_resolution", "text", None, None, None, "Resolution", "Разрешение", "display", True),
        ("panel_type", "text", None, None, None, "Panel", "Тип матрицы", "display", True),
        ("refresh_hz", "number", "Hz", 24, 1000, "Refresh rate", "Частота обновления", "display", True),
        ("aspect_ratio", "text", None, None, None, "Aspect ratio", "Соотношение сторон", "display", False),
    ]]
    + [(c, *s) for c in ("cars", "motorcycles", "mopeds-scooters", "trucks", "vans", "buses") for s in [
        ("body_types", "list", None, None, None, "Body types", "Типы кузова", "general", True),
        ("markets", "list", None, None, None, "Markets with official evidence", "Рынки (по официальным данным)", "general", False),
    ]]
)
