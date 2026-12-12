import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from atlas.normalize import family, key, slugify, strip_brand  # noqa: E402
from atlas.validate import check_era, check_pair, check_range  # noqa: E402
from atlas.importers.excel_gpt import category_for  # noqa: E402


def test_slugify():
    assert slugify("Mercedes-Benz GLE 450") == "mercedes-benz-gle-450"
    assert slugify("Galaxy S24+") == slugify("Galaxy S24 Plus")
    assert slugify("Лада Веста") == "lada-vesta"


def test_family_strips_memory_and_region_but_keeps_model_identity():
    assert family("Galaxy S24 8GB RAM 128GB") == "Galaxy S24"
    assert family("Galaxy S24 (SM-S921B)") == "Galaxy S24"
    assert family("iPad Air Wi-Fi + Cellular") == "iPad Air"
    assert family("Galaxy A5 (2017)") == "Galaxy A5 (2017)"   # год = другая модель
    assert family("Nokia 3310 3G") == "Nokia 3310 3G"          # сеть не срезаем вслепую


def test_strip_brand_and_key():
    assert strip_brand("Samsung Galaxy S24", "Samsung") == "Galaxy S24"
    assert key("Galaxy S-24") == key("galaxy s24")


def test_range():
    assert check_range(5000, 50, 30000)[0] == "ok"
    assert check_range(0, 50, 30000)[0] == "rejected"


def test_era_flags_impossible_ram():
    assert check_era("phones", "ram_gb", 1, 2002)[0] == "suspect"   # Sony Ericsson P800 в TechAPI
    assert check_era("phones", "ram_gb", 8, 2023)[0] == "ok"
    assert check_era("phones", "ram_gb", 1, None)[0] == "ok"        # без года не утверждаем
    assert check_era("cpus", "l3_cache_mb", 96, 1995)[0] == "suspect"  # DEC Alpha 21164 в TechAPI


def test_pair_checks():
    assert "threads" in check_pair("cpus", {"cores": 8, "threads": 4})
    assert check_pair("cpus", {"cores": 8, "threads": 16, "base_clock_ghz": 3, "boost_clock_ghz": 5}) == {}


def test_excel_category_mapping():
    assert category_for("Экскаваторы / краны") == "cranes"
    assert category_for("Пылесосы / роботы / холодильники / стирка / кофе") == "home-appliances"
    assert category_for("Процессоры SoC") == "mobile-chips"
    assert category_for("Что-то новое") is None
