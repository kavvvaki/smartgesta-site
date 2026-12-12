"""Валидаторы значений.

Возвращают (status, note): status = 'ok' | 'suspect' | 'rejected'.
- rejected: значение за жёсткими границами spec_def (например, батарея 0 мАч) — не хранится как факт.
- suspect: значение возможно, но не для этого года/класса (1 ГБ ОЗУ у телефона 2002 года) — уходит на проверку.
Правила основаны на технологических пределах эпохи, а не на «похожести».
"""
from datetime import date

CURRENT_YEAR = date.today().year

# Максимум правдоподобной оперативной памяти (ГБ) для мобильных устройств по году выхода
_MOBILE_RAM_MAX = [(2006, 0.128), (2009, 0.512), (2011, 1), (2013, 3), (2015, 4), (2017, 8), (2019, 12), (2021, 18), (9999, 32)]
# Максимум правдоподобной видеопамяти (ГБ) по году
_GPU_MEM_MAX = [(1998, 0.032), (2002, 0.256), (2005, 0.512), (2008, 2), (2012, 6), (2016, 24), (2020, 48), (9999, 288)]
# Максимум L3-кэша (МБ) по году (серверные чипы включены)
_L3_MAX = [(1999, 4), (2005, 16), (2010, 32), (2015, 128), (2019, 256), (9999, 1536)]
# Максимальная ёмкость батареи телефона (мАч) по году (с запасом под rugged-модели)
_PHONE_BATT_MAX = [(2007, 3000), (2012, 6000), (2016, 10000), (9999, 25000)]


def _limit(table, year):
    for y, v in table:
        if year <= y:
            return v
    return table[-1][1]


def check_range(value, min_value, max_value):
    if value is None:
        return "rejected", "пустое значение"
    if min_value is not None and value < float(min_value):
        return "rejected", f"меньше минимума {min_value}"
    if max_value is not None and value > float(max_value):
        return "rejected", f"больше максимума {max_value}"
    return "ok", None


def check_era(category: str, spec: str, value, year: int | None):
    """Проверка на соответствие эпохе. Без года ничего не утверждаем."""
    if year is None or value is None or not isinstance(value, (int, float)):
        return "ok", None
    if year > CURRENT_YEAR + 1:
        return "suspect", f"год {year} в будущем"
    mobile = category in ("phones", "tablets", "smartwatches", "pdas")
    if mobile and spec == "ram_gb" and value > _limit(_MOBILE_RAM_MAX, year):
        return "suspect", f"{value} ГБ ОЗУ нетипично для {year} г. (предел ~{_limit(_MOBILE_RAM_MAX, year)})"
    if category == "phones" and spec == "battery_mah" and value > _limit(_PHONE_BATT_MAX, year):
        return "suspect", f"{value} мАч нетипично для телефона {year} г."
    if category == "gpus" and spec == "memory_gb" and value > _limit(_GPU_MEM_MAX, year):
        return "suspect", f"{value} ГБ видеопамяти нетипично для {year} г."
    if category == "cpus" and spec == "l3_cache_mb" and value > _limit(_L3_MAX, year):
        return "suspect", f"{value} МБ L3 нетипично для {year} г. (возможно, КБ перепутаны с МБ)"
    return "ok", None


def check_pair(category: str, specs: dict) -> dict:
    """Перекрёстные проверки внутри одной записи. Возвращает {spec: note} для подозрительных."""
    out = {}
    if category == "cpus":
        c, t = specs.get("cores"), specs.get("threads")
        if c and t and t < c:
            out["threads"] = f"потоков ({t}) меньше, чем ядер ({c})"
        b, bo = specs.get("base_clock_ghz"), specs.get("boost_clock_ghz")
        if b and bo and bo < b:
            out["boost_clock_ghz"] = f"турбо ({bo}) ниже базовой ({b})"
    if category == "gpus":
        b, bo = specs.get("base_clock_mhz"), specs.get("boost_clock_mhz")
        if b and bo and bo < b:
            out["boost_clock_mhz"] = f"турбо ({bo}) ниже базовой ({b})"
    return out
