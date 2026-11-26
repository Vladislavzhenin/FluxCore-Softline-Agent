# -*- coding: utf-8 -*-
"""Общий слой памяти агентов: запись фактов, поиск по запросу, выгрузка.
Память доступна всем агентам и хранится в JSON рядом с инструментом."""

import datetime
import json
import os
import re

ОПИСАНИЕ = {
    "инструкция": "Общая память агентов. Действия: «записать» (агент, текст, теги через запятую), «найти» (запрос, можно фильтр по агенту), «выгрузка» (всё). Примеры: действие=записать; агент=Аналитик; текст=Отчёт за март готов; теги=отчёт,март / действие=найти; запрос=отчёт март. Поиск устойчив к падежам (сравнивает по устойчивому префиксу слова). Справка: вызовите со строкой «помощь».",
    "имя": "память_агентов",
    "что_делает": "Общий слой памяти для мультиагентной среды: агенты сохраняют факты и находят их по запросу. Поиск устойчив к падежам (по устойчивому префиксу слова). Хранение - файл память_агентов.json рядом с инструментом.",
    "вход": {
        "действие": "что сделать: записать, найти или выгрузка",
        "агент": "имя агента (для записать; в найти и выгрузка работает как фильтр по агенту)",
        "текст": "факт, который запоминаем (для записать)",
        "теги": "теги через запятую (для записать)",
        "запрос": "что искать (для найти)",
    },
    "выход": {
        "статус": "ок или ошибка",
        "действие": "что выполнено",
        "номер": "номер сохранённой записи (для записать)",
        "найдено": "сколько найдено (для найти)",
        "записи": "список записей (для найти и выгрузка)",
        "всего": "всего записей (для выгрузка)",
        "сообщение": "текст для человека",
        "подсказка": "что попробовать дальше, если ничего не нашлось",
        "предупреждение": "замечание (битый файл памяти, нераспознанное действие)",
        "ошибка": "текст ошибки при внутреннем сбое",
    },

    "english": {
    "инструкция": "Shared agent memory. Actions: «записать» (агент, текст, теги comma-separated), «найти» (запрос, can filter by agent), «выгрузка» (everything). Examples: действие=записать; агент=Аналитик; текст=March report is ready; теги=отчёт,март / действие=найти; запрос=отчёт март. Search is declension-tolerant (compares by stable word prefix). Action names are typed in Russian. Help: call with the string «помощь».",
    "что_делает": "Shared memory layer for a multi-agent environment: agents store facts and find them by query. Search is declension-tolerant (stable word prefix). Stored in память_агентов.json next to the tool.",
    "вход": {
        "действие": "what to do: записать, найти or выгрузка (typed in Russian)",
        "агент": "agent name (for записать; in найти and выгрузка works as an agent filter)",
        "текст": "fact to remember (for записать)",
        "теги": "tags comma-separated (for записать)",
        "запрос": "what to search (for найти)"
    },
    "выход": {
        "статус": "ок or ошибка",
        "действие": "what was done",
        "номер": "number of the saved record (for записать)",
        "найдено": "how many found (for найти)",
        "записи": "list of records (for найти and выгрузка)",
        "всего": "total records (for выгрузка)",
        "сообщение": "human-readable text",
        "подсказка": "what to try next if nothing was found",
        "предупреждение": "note (damaged memory file, unknown action)",
        "ошибка": "error text on an internal failure"
    }
}
}


def _файл():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    return os.path.join(base, "память_агентов.json")


_ПОСЛЕДНЕЕ = {}


def _читать():
    p = _файл()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (ValueError, OSError):
            bak = "%s.bak_%s" % (p, datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
            сохранён = None
            try:
                os.replace(p, bak)
                сохранён = os.path.basename(bak)
            except OSError:
                pass
            if сохранён:
                _ПОСЛЕДНЕЕ["предупреждение"] = (
                    "файл памяти был повреждён; прежние данные сохранены в %s, "
                    "память начата с чистого листа" % сохранён)
            else:
                _ПОСЛЕДНЕЕ["предупреждение"] = (
                    "файл памяти повреждён и не читается; память начата с чистого листа")
            return []
        if isinstance(data, dict) and isinstance(data.get("записи"), list):
            data = data["записи"]
        if not isinstance(data, list):
            data = []
        return data
    return []


def _писать(records):
    with open(_файл(), "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)


def _оценка(запрос, текст, теги):
    """Сколько слов запроса найдено в записи (по префиксу слова)."""
    qtok = [w for w in re.findall(r"[0-9a-zа-яё]+", str(запрос or "").lower()) if len(w) >= 3]
    if not qtok:
        return 0
    hay = " ".join([str(текст or ""), str(теги or "")]).lower()
    htok = set(re.findall(r"[0-9a-zа-яё]+", hay))
    score = 0
    for w in qtok:
        stem = w[:3]
        if w in htok or any(t.startswith(stem) for t in htok):
            score += 1
    return score


_КАРТА = {"записать": ["агент", "текст", "теги"], "найти": ["запрос"]}

def _РАЗБОР_СТРОКИ(строка):
    """Одна строка ввода -> поля по описанию: 'действие || з1 || з2' по карте,
    'поле=знач; поле2=знач' парами, иначе первое слово — действие, остаток — в первое поле действия."""
    _поля = list(ОПИСАНИЕ.get("вход", {}).keys()) if isinstance(ОПИСАНИЕ, dict) else []
    строка = str(строка or "").strip()
    if not строка:
        return {}
    if "||" in строка:
        части = [p.strip() for p in строка.split("||")]
        if "действие" in _поля:
            действ = части[0].lower()
            порядок = _КАРТА.get(действ) or [k for k in _поля if k != "действие"]
            out = {"действие": действ}
            for значение, поле in zip(части[1:], порядок):
                if значение:
                    out[поле] = значение
            return out
        out = {}
        for idx, значение in enumerate(части):
            поле = _поля[idx] if idx < len(_поля) else None
            if поле is None:
                continue
            if значение.startswith(поле + "="):
                значение = значение[len(поле) + 1:]
            out[поле] = значение
        return out
    первый = строка.split(";")[0]
    if "=" in первый:
        out = {}
        for кусок in строка.split(";"):
            кусок = кусок.strip()
            if "=" in кусок:
                k, v = кусок.split("=", 1)
                k = k.strip()
                if k in _поля:
                    out[k] = v.strip()
        if out:
            return out
    if "действие" in _поля:
        слова = строка.split(None, 1)
        действ = слова[0].lower()
        порядок = _КАРТА.get(действ) or [k for k in _поля if k != "действие"]
        out = {"действие": действ}
        if len(слова) > 1 and порядок:
            out[порядок[0]] = слова[1]
        return out
    return {(_поля[0] if _поля else "текст"): строка}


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
    """Страхующий вход: любая неполадка — словарь с «ошибка», не исключение."""
    вход = dict(вход or {})
    if kw:
        вход.update(kw)
    try:
        return _РАБОТА(действие=вход.get("действие", ""),
                       агент=вход.get("агент", ""),
                       текст=вход.get("текст", ""),
                       теги=вход.get("теги", ""),
                       запрос=вход.get("запрос", ""))
    except BaseException as ошибка:
        return {"статус": "ошибка",
                "ошибка": "%s: %s" % (type(ошибка).__name__, ошибка)}


def _РАБОТА(действие="", агент="", текст="", теги="", запрос=""):
    act_raw = str(действие or "").lower().strip()
    act = act_raw
    if act in ("записать", "запись", "сохранить", "add"):
        act = "записать"
    elif act in ("найти", "поиск", "find"):
        act = "найти"
    elif act in ("выгрузка", "выгрузить", "всё", "все", "все записи", "dump"):
        act = "выгрузка"

    if not act:
        if агент and текст:
            return {"статус": "ошибка",
                    "сообщение": "не указано действие: добавь действие=записать, чтобы сохранить факт"}
        act = "найти"
    свободный = False
    if act not in ("", "записать", "найти", "выгрузка"):
        if агент and текст:
            return {"статус": "ошибка",
                    "сообщение": "не указано действие: добавь действие=записать, чтобы сохранить факт"}
        act = "найти"
        запрос = " ".join(x for x in (act_raw, str(агент or ""), str(запрос or "")) if x).strip()
        агент = ""
        свободный = True

    records = _читать()
    предупреждение = _ПОСЛЕДНЕЕ.pop("предупреждение", None)
    if свободный:
        свобод = "действие «%s» не распознано — выполнил поиск по запросу" % act_raw
        предупреждение = (свобод + " | " + предупреждение) if предупреждение else свобод

    if act == "записать":
        if not агент or not текст:
            return {"статус": "ошибка",
                    "сообщение": "для записи нужны поля 'агент' и 'текст'"}
        номера = [r["номер"] for r in records if isinstance(r.get("номер"), int)]
        номер = (max(номера) if номера else 0) + 1
        item = {"номер": номер, "агент": str(агент), "текст": str(текст),
                "теги": str(теги or ""),
                "время": datetime.datetime.now().isoformat(timespec="seconds")}
        records.append(item)
        try:
            _писать(records)
        except OSError as e:
            return {"статус": "ошибка", "действие": "записать",
                    "сообщение": "Не удалось сохранить память: %s" % e}
        resp = {"статус": "ок", "действие": "записать", "номер": номер,
                "сообщение": "запись %d сохранена в общей памяти" % номер}
        if предупреждение:
            resp["предупреждение"] = предупреждение
        return resp

    if act == "найти":
        if not запрос:
            return {"статус": "ошибка",
                    "сообщение": "для поиска укажите поле 'запрос' или напишите текст запроса"}
        pool = records
        if агент:
            pool = [r for r in records if r.get("агент") == str(агент)]
        scored = sorted(((_оценка(запрос, r.get("текст"), r.get("теги")), r) for r in pool),
                        key=lambda x: -x[0])
        found = [r for s, r in scored if s > 0]
        resp = {"статус": "ок", "действие": "найти", "запрос": str(запрос),
                "найдено": len(found), "записи": found}
        if not found:
            resp["подсказка"] = "ничего не нашлось — попробуй другой запрос или действие=выгрузка, чтобы увидеть все записи"
        if предупреждение:
            resp["предупреждение"] = предупреждение
        return resp

    if act == "выгрузка":
        if агент:
            shown = [r for r in records if r.get("агент") == str(агент)]
        else:
            shown = records
        resp = {"статус": "ок", "действие": "выгрузка", "всего": len(shown), "записи": shown}
        if предупреждение:
            resp["предупреждение"] = предупреждение
        return resp

    return {"статус": "ошибка",
            "сообщение": "неизвестное действие: %s. Доступно: записать, найти, выгрузка" % act}


# --- универсальная справка «помощь» (добавлено) ---
_СПРАВКА_СЛОВА = {"помощь", "инструкция", "как пользоваться", "help", "?"}

_run_без_справки = run

def _это_справка(x):
    if not isinstance(x, str):
        return False
    s = x.strip().lower()
    if s in _СПРАВКА_СЛОВА:
        return True
    s = s.strip(" \t.,!?:;\"'«»")
    if s in _СПРАВКА_СЛОВА:
        return True
    if s.startswith("действие="):
        правая = s[len("действие="):].strip(" \t.,!?:;\"'«»")
        if правая in _СПРАВКА_СЛОВА:
            return True
    return False

def run(*args, **kwargs):
    try:
        сырье = [kwargs.get(k) for k in ("действие", "задача", "запрос", "вопрос")]
        сырье += list(args)
        if any(_это_справка(x) for x in сырье):
            return {
                "статус": "ок",
                "действие": "помощь",
                "что_делает": ОПИСАНИЕ.get("что_делает") or ОПИСАНИЕ.get("описание", ""),
                "инструкция": ОПИСАНИЕ.get("инструкция", ""),
                "вход": ОПИСАНИЕ.get("вход", {}),
                "выход": ОПИСАНИЕ.get("выход", {}),
            }
    except Exception:
        pass
    return _run_без_справки(*args, **kwargs)
