# -*- coding: utf-8 -*-
# Инструмент для FluxCore: поиск похожих инцидентов в журнале.
import json
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Сравнивает новый инцидент с журналом прошлых и возвращает до трёх самых похожих с их решениями и оценкой сходства. Поля: «инцидент» (текст), «журнал» — путь к json, JSON-строка, список записей или словарь с ключом записи/инциденты. Пример: инцидент=Диск на сервере заполнен; журнал=C:\\журнал\\инциденты.json. Если журнал пуст — «предупреждение» с подсказкой. Справка: вызовите со строкой «помощь».",
    "имя": "поиск_похожих_инцидентов",
    "что_делает": "Сравнивает новый инцидент с журналом прошлых инцидентов (JSON-файл, строка JSON, список или словарь) и возвращает до трёх самых похожих записей с их решениями и оценкой сходства.",
    "вход": {
        "инцидент": "текст нового инцидента",
        "журнал": "путь к JSON-файлу журнала, строка JSON, список записей или словарь с ключом записи/инциденты"
    },
    "выход": {
        "найдено": "число совпадений до среза",
        "похожие": "до трёх записей: сходство, описание, решение",
        "предупреждение": "подсказка, если журнал пуст или совпадений нет",
        "ошибка": "текст ошибки, если работать не удалось",
    },
    "english": {
        "инструкция": "Compares a new incident against a log of past ones and returns up to three closest matches with their solutions and a similarity score. Fields: «инцидент» (text), «журнал» — path to a json file, JSON string, list of records or a dict with key записи/инциденты. Example: инцидент=Disk on the server is full; журнал=C:\\log\\incidents.json. If the log is empty — a «предупреждение» with a hint. Help: call with the string «помощь».",
        "что_делает": "Compares a new incident against a log of past incidents (JSON file, JSON string, list or dict) and returns up to three closest records with their solutions and similarity score.",
        "вход": {
            "инцидент": "text of the new incident",
            "журнал": "path to the log JSON file, JSON string, list of records or a dict with key записи/инциденты"
        },
        "выход": {
            "найдено": "number of matches before the cut",
            "похожие": "up to three records: similarity, description, solution",
            "предупреждение": "hint if the log is empty or nothing matched",
            "ошибка": "error text if it failed to work"
        }
    }
}


def _прочитать_файл(путь):
    try:
        with open(путь, "r", encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(путь, "r", encoding="cp1251") as f:
            return f.read()


def _префиксы(text):
    words = set(re.findall(r"[а-яёa-z0-9]+", text.lower()))
    return {w[:4] for w in words if len(w) >= 4}


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


def run(*args, **kwargs):
    данные = {}
    for _a in args:
        if isinstance(_a, dict):
            данные.update(_a)
        elif isinstance(_a, list):
            данные["журнал"] = _a
        elif isinstance(_a, str) and _a.strip():
            данные.update(_РАЗБОР_СТРОКИ(_a))
    if kwargs:
        данные.update(kwargs)
    return _ОБРАБОТКА(данные)


def _ОБРАБОТКА(vhod=None, **kw):
    if not vhod and kw:
        vhod = dict(kw)
    try:
        incident = ""
        журнал = None
        if isinstance(vhod, dict):
            incident = str(vhod.get("инцидент") or vhod.get("текст") or "")
            журнал = vhod.get("журнал")
            if журнал is None and vhod.get("файл_журнала"):
                журнал = vhod.get("файл_журнала")
        elif isinstance(vhod, str):
            incident = vhod
        elif isinstance(vhod, list):
            журнал = vhod
        if not incident:
            return {"ошибка": "Не задан инцидент. Укажите текст в параметре 'инцидент'."}
        if журнал is None or (isinstance(журнал, str) and not журнал.strip()):
            return {"ошибка": "Не задан журнал. Укажите путь к JSON-файлу, строку JSON, список записей или словарь с ключом 'записи'."}

        if isinstance(журнал, list):
            data = журнал
        elif isinstance(журнал, dict):
            data = журнал.get("записи") or журнал.get("инциденты") or []
        elif isinstance(журнал, str):
            журнал = tool_common.срезать_кавычки(журнал)
            if os.path.isdir(журнал):
                return {"ошибка": "Указана папка, а не файл журнала: %s" % журнал}
            if os.path.isfile(журнал):
                текст = _прочитать_файл(журнал)
                try:
                    data = json.loads(текст)
                except ValueError:
                    return {"ошибка": "Файл журнала %s найден, но внутри не JSON" % журнал}
            else:
                try:
                    data = json.loads(журнал)
                except ValueError:
                    return {"ошибка": "Журнал не разобран: передайте путь к JSON-файлу, строку JSON, список записей или словарь с ключом 'записи'"}
        else:
            return {"ошибка": "Журнал не разобран: передайте путь к JSON-файлу, строку JSON, список записей или словарь с ключом 'записи'"}
        if isinstance(data, dict):
            data = data.get("записи") or data.get("инциденты") or []
        if not isinstance(data, list):
            return {"ошибка": "Журнал должен быть списком записей с полями 'описание' и 'решение'."}
        if not data:
            return {"найдено": 0, "похожие": [],
                    "предупреждение": "Журнал пуст — сравнивать не с чем: пополните его записями"}

        base = _префиксы(incident)
        found = []
        for rec in data:
            if not isinstance(rec, dict):
                continue
            desc = str(rec.get("описание") or rec.get("текст") or "")
            if not desc:
                continue
            other = _префиксы(desc)
            union = len(base | other)
            score = (2.0 * len(base & other) / union) if union else 0.0
            if score > 0:
                found.append({
                    "сходство": round(score, 2),
                    "описание": desc,
                    "решение": str(rec.get("решение") or ""),
                })
        found.sort(key=lambda r: -r["сходство"])
        ответ = {"найдено": len(found), "похожие": found[:3]}
        if not found:
            ответ["предупреждение"] = "Совпадений нет: проверьте формулировки или пополните журнал прошлыми случаями с решениями"
        return ответ
    except Exception as exc:
        return {"ошибка": "Не удалось выполнить поиск: " + str(exc)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)