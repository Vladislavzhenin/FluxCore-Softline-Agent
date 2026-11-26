# -*- coding: utf-8 -*-
"""История действий агентов: запись события, история с фильтром и лимитом, очистка.
Если __file__ недоступен, используется папка FluxCore.

Повреждённый файл данных не затирается: при первом же обращении он целиком
сохраняется в журнал_действий_данные.json.bak, журнал продолжает работать
с пустого листа. Сохранение атомарное (через временный файл), так что обрыв
записи не оставит на диске битый JSON."""
import json
import os
from datetime import datetime

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Общий журнал действий агентов. Действия: «записать» (агент, событие), «история» (агент — фильтр, событие — поиск по тексту, лимит — сколько последних), «очистить». Примеры: действие=записать; агент=Аналитик; событие=проверил акт №5 / действие=история; агент=Аналитик; лимит=10. Записи хранятся с меткой времени; повреждённый файл уходит в .bak. Справка: вызовите со строкой «помощь».",
    "имя": "журнал_действий",
    "что_делает": "Общий журнал действий агентов: запись события со временем, история с фильтром по агенту и поиском по событию, лимитом и очистка.",
    "вход": {
        "действие": "что сделать: записать, история или очистить (пусто — история)",
        "агент": "имя агента (для записать; для истории — фильтр по агенту)",
        "событие": "что произошло (для записать; для истории — поиск по тексту)",
        "лимит": "сколько последних записей показать (для истории, по умолчанию 50, 0 — все)",
    },
    "выход": {
        "статус": "ok или ошибка",
        "сообщение": "что произошло",
        "количество": "сколько записей возвращено",
        "всего": "сколько записей прошло фильтры до лимита",
        "записи": "список записей",
        "всего_записей": "всего записей в журнале (для записать)",
    },
    "english": {
        "инструкция": "Shared action log. Actions: «записать» (агент, событие), «история» (агент — filter, событие — text search, лимит — how many recent), «очистить». Examples: действие=записать; агент=Аналитик; событие=checked act #5 / действие=история; агент=Аналитик; лимит=10. Records are stored with a timestamp; a damaged file is moved to .bak. Action names are typed in Russian. Help: call with the string «помощь».",
        "что_делает": "Shared action log of agents: record an event with a timestamp, history with filtering by agent and text search, with a limit, and clearing.",
        "вход": {
            "действие": "what to do: записать, история or очистить (empty — history; typed in Russian)",
            "агент": "agent name (for записать; for история — filter by agent)",
            "событие": "what happened (for записать; for история — text search)",
            "лимит": "how many recent records to show (for история; default 50, 0 — all)"
        },
        "выход": {
            "статус": "ok or error",
            "сообщение": "what happened",
            "количество": "how many records returned",
            "всего": "how many records passed the filters before the limit",
            "записи": "list of records",
            "всего_записей": "total records in the log (for записать)"
        }
    }
}

try:
    _ПАПКА = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "FluxCore")
except NameError:
    try:
        _ПАПКА = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "FluxCore")
    except Exception:
        _ПАПКА = os.getcwd()

ФАЙЛ = os.path.join(_ПАПКА, "журнал_действий_данные.json")


def _загрузить():
    if not os.path.exists(ФАЙЛ):
        return []
    try:
        with open(ФАЙЛ, "r", encoding="utf-8") as f:
            данные = json.load(f)
    except (OSError, ValueError):
        try:
            os.replace(ФАЙЛ, ФАЙЛ + ".bak")
        except OSError:
            pass
        return []
    if not isinstance(данные, list):
        try:
            os.replace(ФАЙЛ, ФАЙЛ + ".bak")
        except OSError:
            pass
        return []
    return [z for z in данные if isinstance(z, dict)]


def _сохранить(записи):
    каталог = os.path.dirname(ФАЙЛ)
    if каталог and not os.path.exists(каталог):
        os.makedirs(каталог, exist_ok=True)
    врем = ФАЙЛ + ".tmp"
    with open(врем, "w", encoding="utf-8") as f:
        json.dump(записи, f, ensure_ascii=False, indent=2)
    os.replace(врем, ФАЙЛ)


_СИНОНИМЫ = {
    "напиши": "записать", "написать": "записать",
    "лог": "история", "журнал": "история",
    "сброс": "очистить", "стереть": "очистить",
}


def _норм_действие(д):
    д = str(д or "").strip().lower()
    return _СИНОНИМЫ.get(д, д) or "история"


_КАРТА = {"записать": ["агент", "событие"], "история": ["агент"]}


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ), _КАРТА)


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


def _ОБРАБОТКА(данные=None):
    данные = данные or {}
    действие = _норм_действие(данные.get("действие"))

    if действие == "записать":
        агент = str(данные.get("агент") or "").strip()
        событие = str(данные.get("событие") or "").strip()
        if not агент or not событие:
            return {"статус": "ошибка", "сообщение": "Нужны агент и событие."}
        записи = _загрузить()
        записи.append({"время": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                       "агент": агент, "событие": событие})
        try:
            _сохранить(записи)
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось сохранить: %s" % e}
        return {"статус": "ok", "сообщение": "Событие записано.", "всего_записей": len(записи)}

    if действие == "история":
        все = _загрузить()
        агент_фильтр = str(данные.get("агент") or "").strip()
        событие_фильтр = str(данные.get("событие") or "").strip().lower()
        записи = все
        if агент_фильтр:
            записи = [z for z in записи if str(z.get("агент") or "") == агент_фильтр]
        if событие_фильтр:
            записи = [z for z in записи if событие_фильтр in str(z.get("событие") or "").lower()]
        всего = len(записи)
        try:
            лимит = int(данные.get("лимит") or 50)
        except (TypeError, ValueError):
            лимит = 50
        if лимит > 0:
            записи = записи[-лимит:]
        return {"статус": "ok", "количество": len(записи), "всего": всего,
                "записи": записи}

    if действие == "очистить":
        try:
            _сохранить([])
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось очистить: %s" % e}
        return {"статус": "ok", "сообщение": "Журнал очищен."}

    return {"статус": "ошибка", "сообщение": "Неизвестное действие.",
            "допустимо": "записать, история, очистить"}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)