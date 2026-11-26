# -*- coding: utf-8 -*-
# Инструмент для FluxCore: проверка данных документа по правилам.
import json
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Сверяет данные документа с правилами: обязательные поля, лимиты (мин/макс), форматы. Поля «данные» и «правила» — словарь, JSON-строка или путь к json-файлу. Пример: данные=C:\\папка\\данные.json; правила=C:\\папка\\правила.json. В ответе «пройдено» (true/false), «нарушения», «проверено_условий», «предупреждение». Пустое значение при лимите считается «не числом» — обязательность проверяется отдельно. Справка доступна всегда: вызовите со строкой «помощь».",
    "имя": "проверка_правил",
    "что_делает": "Сверяет данные с правилами: обязательные поля, лимиты (мин/макс), форматы. Возвращает вердикт 'пройдено/не пройдено' и список нарушений.",
    "вход": {
        "данные": "JSON, словарь или путь к JSON-файлу данных",
        "правила": "JSON, словарь или путь к JSON-файлу правил",
    },
    "выход": {
        "пройдено": "булево: все проверки без нарушений",
        "проверено_условий": "сколько условий фактически проверено",
        "пропущено_условий": "сколько условий пропущено (нет поля в данных, некорректная секция правил)",
        "нарушения": "список текстов нарушений",
        "предупреждение": "замечание по вводу или правилам",
        "ошибка": "текст ошибки, если работать не удалось",
    },
    "english": {
        "инструкция": "Checks document data against rules: required fields, limits (min/max), formats. Fields «данные» and «правила» — a dict, JSON string or path to a json file. Example: данные=C:\\folder\\data.json; правила=C:\\folder\\rules.json. In the answer: «пройдено» (true/false), «нарушения», «проверено_условий», «предупреждение». An empty value with a limit counts as «not a number» — requiredness is checked separately. Help is always available: call with the string «помощь».",
        "что_делает": "Checks data against rules: required fields, limits (min/max), formats. Returns a passed/failed verdict and a list of violations.",
        "вход": {
            "данные": "JSON, dict or path to a JSON file of data",
            "правила": "JSON, dict or path to a JSON file of rules"
        },
        "выход": {
            "пройдено": "boolean: all checks passed",
            "проверено_условий": "how many conditions were actually checked",
            "пропущено_условий": "how many conditions were skipped (field missing in data, malformed rule section)",
            "нарушения": "list of violation texts",
            "предупреждение": "note about input or rules",
            "ошибка": "error text if it failed to work"
        }
    }
}

_ПАРЫ_КАВЫЧЕК = {'"': '"', "'": "'", "«": "»", "“": "”"}


def _читать_файл(путь):
    with open(путь, "rb") as f:
        сырьё = f.read()
    for кодировка in ("utf-8-sig", "cp1251"):
        try:
            return сырьё.decode(кодировка)
        except UnicodeDecodeError:
            continue
    return сырьё.decode("utf-8-sig", errors="replace")


def _load(src, label):
    if isinstance(src, (dict, list, int, float, bool)) or src is None:
        if isinstance(src, (dict, list)):
            return src, None
        return None, "Параметр '%s' не задан" % label
    s = tool_common.срезать_кавычки(src)
    if not s:
        return None, "Параметр '%s' не задан" % label
    if os.path.isdir(s):
        return None, "Указана папка, а не файл: %s" % s
    if os.path.isfile(s):
        try:
            text = _читать_файл(s)
        except OSError as e:
            return None, "Не удалось прочитать файл '%s': %s" % (s, e)
        try:
            return json.loads(text), None
        except ValueError as e:
            return None, "Файл '%s' найден, но внутри не JSON (%s)" % (os.path.basename(s), e)
    try:
        return json.loads(s), None
    except ValueError as e:
        return None, ("Параметр '%s' не разобран: это не путь к существующему файлу "
                      "и не JSON (%s)" % (label, e))


def _как_число(значение):
    if значение is None:
        return None
    текст = str(значение).replace("\u00a0", " ").replace(" ", "").replace(",", ".")
    try:
        return float(текст)
    except (TypeError, ValueError):
        return None


def _выполнить(вход):
    data_src = вход.get("данные")
    rules_src = вход.get("правила")
    data, ошибка = _load(data_src, "данные")
    if ошибка:
        return {"ошибка": "Не заданы данные: " + ошибка if "не задан" in ошибка.lower() else ошибка}
    rules, ошибка = _load(rules_src, "правила")
    if ошибка:
        return {"ошибка": "Не заданы правила: " + ошибка if "не задан" in ошибка.lower() else ошибка}
    if not isinstance(data, dict):
        return {"ошибка": "Данные должны быть словарем или JSON-объектом."}
    if not isinstance(rules, dict):
        return {"ошибка": "Правила должны быть словарем или JSON-объектом."}
    нарушения, предупреждения = [], []
    проверено, пропущено = 0, 0

    обяз = rules.get("обязательные", [])
    if not isinstance(обяз, list):
        предупреждения.append("секция 'обязательные' должна быть списком — пропущена")
    else:
        for поле in обяз:
            проверено += 1
            значение = data.get(поле)
            if значение is None or значение == "":
                нарушения.append("Отсутствует обязательное поле: " + str(поле))

    лимиты = rules.get("лимиты", {})
    if not isinstance(лимиты, dict):
        предупреждения.append("секция 'лимиты' должна быть словарём — пропущена")
        лимиты = {}
    for поле, лим in лимиты.items():
        if поле not in data or data.get(поле) is None:
            пропущено += 1
            предупреждения.append("поле '%s': нет в данных, лимит не проверен" % str(поле))
            continue
        проверено += 1
        значение = _как_число(data.get(поле))
        if значение is None:
            нарушения.append("Поле '" + str(поле) + "': значение не число")
            continue
        if not isinstance(лим, dict):
            пропущено += 1
            предупреждения.append("лимит для '%s' задан не словарём (мин/макс) — не проверен" % str(поле))
            continue
        vmin = _как_число(лим.get("мин")) if лим.get("мин") is not None else None
        vmax = _как_число(лим.get("макс")) if лим.get("макс") is not None else None
        if лим.get("мин") is not None and vmin is None:
            пропущено += 1
            предупреждения.append("лимит 'мин' для '%s' не число — не проверен" % str(поле))
        elif vmin is not None and значение < vmin:
            нарушения.append("Поле '" + str(поле) + "': " + str(значение) + " меньше минимума " + str(лим.get("мин")))
        if лим.get("макс") is not None and vmax is None:
            пропущено += 1
            предупреждения.append("лимит 'макс' для '%s' не число — не проверен" % str(поле))
        elif vmax is not None and значение > vmax:
            нарушения.append("Поле '" + str(поле) + "': " + str(значение) + " больше максимума " + str(лим.get("макс")))

    форматы = rules.get("форматы", {})
    if not isinstance(форматы, dict):
        предупреждения.append("секция 'форматы' должна быть словарём — пропущена")
        форматы = {}
    for поле, пат in форматы.items():
        if поле not in data or not data.get(поле):
            пропущено += 1
            continue
        проверено += 1
        текст = str(data.get(поле))
        try:
            ок = re.match(str(пат), текст)
        except re.error as e:
            нарушения.append("Поле '" + str(поле) + "': неверное регулярное выражение в правилах (" + str(e) + ")")
            предупреждения.append("формат для '%s' не проверен из-за неверного выражения" % str(поле))
            continue
        if not ок:
            нарушения.append("Поле '" + str(поле) + "': не соответствует формату " + str(пат))

    ответ = {
        "пройдено": len(нарушения) == 0,
        "проверено_условий": проверено,
        "нарушения": нарушения,
    }
    if пропущено:
        ответ["пропущено_условий"] = пропущено
    if предупреждения:
        ответ["предупреждение"] = "; ".join(предупреждения)
    return ответ


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


def run(*args, **kwargs):
    данные = {}
    for _a in args:
        if isinstance(_a, dict):
            данные.update(_a)
        elif isinstance(_a, str) and _a.strip():
            данные.update(_РАЗБОР_СТРОКИ(_a))
    if kwargs:
        данные.update(kwargs)
    return _ОБРАБОТКА(данные)


def _ОБРАБОТКА(вход=None, **kw):
    вход = dict(вход or {})
    if kw:
        вход.update(kw)
    try:
        return _выполнить(вход)
    except BaseException as ошибка:
        return {"ошибка": "%s: %s" % (type(ошибка).__name__, ошибка)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)