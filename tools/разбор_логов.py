# -*- coding: utf-8 -*-
# Инструмент для FluxCore: сводка по лог-файлу.
import os
import re

ОПИСАНИЕ = {
    "инструкция": "Читает файл лога и даёт сводку: сколько ошибок/предупреждений/инфо-строк, топ-5 частых сообщений и последний инцидент со временем. Вызов: файл=C:\\логи\\app.log (кавычки из проводника можно не убирать). Лог может быть в utf-8 или cp1251. Пустой лог — появится «предупреждение». «Последний_инцидент» берётся только из строк ERROR/CRITICAL/FATAL. Справка: вызовите со строкой «помощь».",
    "имя": "разбор_логов",
    "что_делает": "Читает файл лога и возвращает сводку: количество ошибок, предупреждений и инфо-строк, топ частых сообщений и последний инцидент со временем и чистым текстом.",
    "вход": {
        "файл": "путь к файлу лога"
    },
    "выход": {
        "файл": "путь к разобранному логу",
        "всего_строк": "число непустых строк",
        "ошибки": "число ERROR/CRITICAL/FATAL-строк",
        "предупреждения": "число WARN-строк",
        "инфо": "число INFO-строк",
        "топ_сообщений": "список пар [сообщение, сколько раз] — до 5 самых частых",
        "последний_инцидент": "время и чистый текст последней ERROR-строки",
        "предупреждение": "пояснение, если лог пуст или файл не прочитался",
        "ошибка": "текст ошибки, если выполнить разбор не удалось"
    },

    "english": {
    "инструкция": "Reads a log file and gives a summary: how many errors/warnings/info lines, top-5 frequent messages and the last incident with its time. Call: файл=C:\\logs\\app.log (quotes from Explorer may stay). The log may be utf-8 or cp1251. An empty log — a «предупреждение» appears. «Последний_инцидент» is taken only from ERROR/CRITICAL/FATAL lines. Help: call with the string «помощь».",
    "что_делает": "Reads a log file and returns a summary: counts of errors, warnings and info lines, top frequent messages and the last incident with time and clean text.",
    "вход": {
        "файл": "path to the log file"
    },
    "выход": {
        "файл": "path of the parsed log",
        "всего_строк": "number of non-empty lines",
        "ошибки": "number of ERROR/CRITICAL/FATAL lines",
        "предупреждения": "number of WARN lines",
        "инфо": "number of INFO lines",
        "топ_сообщений": "list of pairs [message, count] — top 5 most frequent",
        "последний_инцидент": "time and clean text of the last ERROR line",
        "предупреждение": "explanation if the log is empty or the file failed to read",
        "ошибка": "error text if parsing failed"
    }
}
}

MARK_ERR = re.compile(r"ERROR|CRITICAL|FATAL|ошибка|критич", re.IGNORECASE)
MARK_WARN = re.compile(r"WARN|ПРЕДУПРЕЖД", re.IGNORECASE)
MARK_INFO = re.compile(r"INFO|ИНФО", re.IGNORECASE)
RE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}")


def _чистый_путь(s):
    s = str(s or "").strip()
    if len(s) >= 2:
        for a, b in (("«", "»"), ("\u201c", "\u201d"), ('"', '"'), ("'", "'"), ("`", "`")):
            if s.startswith(a) and s.endswith(b):
                return s[1:-1].strip()
    return s


def _read(path):
    for enc in ("utf-8", "cp1251"):
        try:
            with open(path, "r", encoding=enc, errors="strict") as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _clean(line, time_m):
    text = line
    if time_m:
        text = text.replace(time_m.group(0), "", 1)
    text = MARK_ERR.sub("", text)
    text = MARK_WARN.sub("", text)
    text = MARK_INFO.sub("", text)
    return text.strip(" \t-|:,,")


_КАРТА = {}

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

def _ОБРАБОТКА(vhod=None, **kw):
    if not vhod and kw:
        vhod = dict(kw)
    try:
        path = None
        if isinstance(vhod, dict):
            for key in ("файл", "путь", "path", "файл_лога"):
                if vhod.get(key):
                    path = vhod.get(key)
                    break
        elif isinstance(vhod, str):
            path = vhod
        if not path:
            return {"ошибка": "Не указан путь к файлу лога. Укажите его в параметре 'файл'."}
        path = _чистый_путь(path)
        if os.path.isdir(path):
            return {"ошибка": "Указана папка, а не файл лога: %s. Укажите путь к конкретному файлу." % path}
        if not os.path.isfile(path):
            return {"ошибка": "Файл лога не найден: %s. Проверьте путь." % path}
        try:
            raw = _read(path)
        except PermissionError:
            return {"ошибка": "Не удалось прочитать лог: вероятно, файл занят другим приложением или нет прав доступа."}
        except OSError as exc:
            return {"ошибка": "Не удалось прочитать лог: %s" % str(exc)[:160]}
        lines = [ln for ln in raw.splitlines() if ln.strip()]
        if not lines:
            return {"файл": path, "всего_строк": 0, "ошибки": 0, "предупреждения": 0,
                    "инфо": 0, "топ_сообщений": [], "последний_инцидент": None,
                    "предупреждение": "Файл пуст — строк для разбора нет."}
        n_err = n_warn = n_info = 0
        counts = {}
        last_inc = None
        for ln in lines:
            tm = RE_TIME.search(ln)
            if MARK_ERR.search(ln):
                n_err += 1
                key = _clean(ln, tm)
                counts[key] = counts.get(key, 0) + 1
                last_inc = {"время": tm.group(0) if tm else "", "сообщение": key}
            elif MARK_WARN.search(ln):
                n_warn += 1
            elif MARK_INFO.search(ln):
                n_info += 1
            else:
                key = _clean(ln, tm)
                if key:
                    counts[key] = counts.get(key, 0) + 1
        top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
        return {
            "файл": path,
            "всего_строк": len(lines),
            "ошибки": n_err,
            "предупреждения": n_warn,
            "инфо": n_info,
            "топ_сообщений": [[k, v] for k, v in top],
            "последний_инцидент": last_inc,
        }
    except Exception as exc:
        return {"ошибка": "Не удалось разобрать лог: " + str(exc)[:200]}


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
