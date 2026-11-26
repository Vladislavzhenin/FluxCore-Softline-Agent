# -*- coding: utf-8 -*-
"""Разбор задания по-человечески: правила замены/удаления, вставки, проверки.
Принимает текст задания (поле 'задача' или 'запрос'), путь к методичке
(txt со строками «слово — замена») и поля 'найти'/'нет'. Отдаёт правила,
вставки и списки для проверки_документа."""
import re
import os

ОПИСАНИЕ = {
    "инструкция": "Разбирает человеческий текст задания в правила для замены_в_документе и проверка_документа. Главное поле — «задача» или «запрос»: «замени все вхождения 2023 на 2024», «удали слово ВНИМАНИЕ», «вставь после слова ИТОГО текст Итоговая сумма», «проверь что есть Подпись». Можно несколько команд через «|». Дополнительно: «методичка» (путь к txt со строками «слово — замена»), «найти» и «нет» (тексты через «|»). Выход: «правила», «вставки», «найти», «нет», «непонятые», «предупреждение». Непонятые куски не пропадают — попадают в «непонятые» с подсказкой. Справка: вызовите со строкой «помощь».",
    "имя": "разбор_задачи",
    "что_делает": "Разбирает строку задания по-человечески: правила замены, вставки, проверки",
    "вход": {
        "задача": "строка вида шаблоны_папка=...;запрос=замени X на Y",
        "запрос": "задание текстом, можно несколько через | (замени/удали/вставь/проверь)",
        "методичка": "путь к txt-файлу со строками «слово — замена»",
        "найти": "тексты, которые должны быть в документе, через |",
        "нет": "тексты, которых быть не должно, через |",
    },
    "выход": {"правила": "список пар", "вставки": "список", "найти": "список",
              "нет": "список", "непонятые": "список строк",
              "предупреждение": "что не поняли в задании", "ошибка": "текст ошибки"},

    "english": {
    "инструкция": "Parses a human-written task into rules for замена_в_документе and проверка_документа. Main field — «задача» or «запрос»: «замени все вхождения 2023 на 2024», «удали слово ВНИМАНИЕ», «вставь после слова ИТОГО текст Итоговая сумма», «проверь что есть Подпись». Several commands can be joined with «|». Also: «методичка» (path to a txt with lines «word — replacement»), «найти» and «нет» (texts separated by «|»). Output: «правила», «вставки», «найти», «нет», «непонятые», «предупреждение». Unparsed pieces are not lost — they go to «непонятые» with a hint. Commands are typed in Russian. Help: call with the string «помощь».",
    "что_делает": "Parses a human-written task string: replacement rules, insertions, checks",
    "вход": {
        "задача": "a string like шаблоны_папка=...;запрос=замени X на Y",
        "запрос": "the task as text, several can be joined with | (замени/удали/вставь/проверь; typed in Russian)",
        "методичка": "path to a txt file with lines «word — replacement»",
        "найти": "texts that must be in the document, separated by |",
        "нет": "texts that must not be present, separated by |"
    },
    "выход": {
        "правила": "list of pairs",
        "вставки": "list",
        "найти": "list",
        "нет": "list",
        "непонятые": "list of lines",
        "предупреждение": "what was not understood in the task",
        "ошибка": "error text"
    }
}
}


def _strip_end(s):
    s = s.rstrip()
    if s.endswith(".") and len(s) >= 2 and s[-2].isdigit():
        s = s[:-1].rstrip()
    return s

_FILLER_PREFIX = re.compile(
    r"^\s*(?:(?:все|всё|везде|во\s+всём|все\s+вхождения|вхождения|дату|даты|слово|слова|текст|фразу|надпись|число|числа|пожалуйста|плз)[,;:]?\s+)+", re.I)

def _strip_fillers(s):
    s = s.strip()
    while True:
        m = _FILLER_PREFIX.match(s)
        if not m or m.group(0).strip() == s.strip():
            return s
        s = s[m.end():].strip()

def _unquote(s):
    s = s.strip()
    if len(s) >= 2:
        for a, b in (("«", "»"), ("“", "”"), ('"', '"'), ("'", "'"), ("`", "`")):
            if s.startswith(a) and s.endswith(b):
                return s[1:-1].strip()
    return s

_FILL = r"(?:все|всё|везде|во\s+всём|все\s+вхождения|вхождения|дату|даты|слово|слова|текст|фразу|надпись|число|числа|пожалуйста|плз)"

REPLACE_RE = re.compile(
    r"^\s*(?:ну\s+|пожалуйста\s+|прошу\s+|плиз\s+)?"
    r"(?:замени|заменить|заменяй|поменяй|поменяйте|поменять|измени|изменить|подмени|сделай\s+замену)\s*[,;:]?\s+"
    r"(?:" + _FILL + r"\s+)*"
    r"(.+?)"
    r"(?:\s+на\s+|\s*(?:->|=>|→|=)\s*)"
    r"(.+?)\s*$", re.I | re.S)

DELETE_RE = re.compile(
    r"^\s*(?:удали|удалить|убери|вырежи)\s*[,;:]?\s+"
    r"(?:" + _FILL + r"\s+)*"
    r"(.+?)\s*$", re.I | re.S)

INS_WHERE = r"(?:сразу\s+после|после|перед|до)"

INSERT_RE_1 = re.compile(
    r"^\s*(?:вставь|вставить|добавь|добавить)\s*[,;:]?\s+"
    r"(" + INS_WHERE + r")\s+(.+?)\s+(?:текст|строку|фразу)\s+(.+?)\s*$", re.I | re.S)

INSERT_RE_2 = re.compile(
    r"^\s*(?:вставь|вставить|добавь|добавить)\s*[,;:]?\s+(?:текст|строку|фразу)\s+(.+?)\s+"
    r"(" + INS_WHERE + r")\s+(.+?)\s*$", re.I | re.S)

CHECK_HAS_RE = re.compile(
    r"^\s*провер(?:ь|ить)?\s*(?:что\s+)?(?:там\s+)?"
    r"(?:есть|найд[её]тся|должно\s+быть|должно\s+встречаться)\s+(.+?)\s*$", re.I | re.S)

CHECK_NO_RE = re.compile(
    r"^\s*(?:провер(?:ь|ить)?\s*(?:что\s+)?)?"
    r"(?:нет|не\s+должно\s+(?:быть|встречаться))\s+(.+?)\s*$", re.I | re.S)


def _выглядит_командой(s):
    """Строка похожа на команду разбора (замени/удали/вставь/проверь)?"""
    return any(rx.match(s) for rx in
               (REPLACE_RE, DELETE_RE, INSERT_RE_1, INSERT_RE_2, CHECK_HAS_RE, CHECK_NO_RE))


def split_list(s):
    return [x.strip() for x in re.split(r"\|", s or "") if x.strip()]


def _прочитать_методичку(путь):
    """Читает методичку: utf-8-sig -> cp1251 с падением."""
    try:
        with open(путь, "rb") as f:
            raw = f.read()
    except OSError as e:
        return None, "Не удалось прочитать методичку %s: %s" % (путь, e)
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return raw.decode(enc), None
        except UnicodeDecodeError:
            continue
    return None, "Не удалось определить кодировку методички %s" % путь


def understand_query(data):
    rules, inserts, find_list, no_list, unknown = [], [], [], [], []
    seen_r, seen_f, seen_n = set(), set(), set()

    def add_rule(a, b):
        a, b = _unquote(_strip_fillers(a)), _unquote(b)
        if a and a.lower() not in seen_r:
            seen_r.add(a.lower())
            rules.append((a, _strip_end(b)))

    chunks = [c.strip() for c in re.split(r"\||\n", str(data.get("запрос", "") or "")) if c.strip()]
    for chunk in chunks:
        m = REPLACE_RE.match(chunk)
        if m:
            add_rule(m.group(1), m.group(2)); continue
        m = DELETE_RE.match(chunk)
        if m:
            add_rule(m.group(1), ""); continue
        m = INSERT_RE_1.match(chunk)
        if m:
            where = "после" if "после" in m.group(1).lower() else "до"
            inserts.append((where, _unquote(m.group(2)), _unquote(m.group(3)))); continue
        m = INSERT_RE_2.match(chunk)
        if m:
            where = "после" if "после" in m.group(2).lower() else "до"
            inserts.append((where, _unquote(m.group(3)), _unquote(m.group(1)))); continue
        m = CHECK_HAS_RE.match(chunk)
        if m:
            x = _unquote(m.group(1))
            if x and x.lower() not in seen_f:
                seen_f.add(x.lower()); find_list.append(x)
            continue
        m = CHECK_NO_RE.match(chunk)
        if m:
            x = _unquote(m.group(1))
            if x and x.lower() not in seen_n:
                seen_n.add(x.lower()); no_list.append(x)
            continue
        unknown.append(chunk)

    met = str(data.get("методичка", "") or "")
    if met and os.path.isfile(met):
        текст, ошибка = _прочитать_методичку(met)
        if текст is None:
            unknown.append("методичка не прочитана: " + ошибка)
        else:
            DASH_RE = re.compile(r"\s+[—–-]\s+")
            for line in текст.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                m = DASH_RE.split(line, maxsplit=1)
                if len(m) == 2:
                    add_rule(m[0], m[1])
    elif met:
        unknown.append("методичка не найдена: %s" % met)

    for x in split_list(data.get("найти", "")):
        x = _unquote(x)
        if x and x.lower() not in seen_f:
            seen_f.add(x.lower()); find_list.append(x)
    for x in split_list(data.get("нет", "")):
        x = _unquote(x)
        if x and x.lower() not in seen_n:
            seen_n.add(x.lower()); no_list.append(x)
    return rules, inserts, find_list, no_list, unknown


_КЛЮЧИ = ("запрос", "методичка", "найти", "нет")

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


def _ОБРАБОТКА(вход=None, **kw):
    """Страхующий вход: любая неполадка — словарь с ошибкой, не исключение."""
    try:
        return _выполнить(вход or dict(kw))
    except BaseException as ошибка:
        return {"ошибка": "%s: %s" % (type(ошибка).__name__, ошибка)}


def _выполнить(вход):
    строка = str(вход.get("задача") or "").strip()
    данные = {}
    свободные = []
    for p in (p.strip() for p in строка.split(";")):
        if not p:
            continue
        if "=" in p:
            k, v = p.split("=", 1)
            k = k.strip().lower()
            if k in _КЛЮЧИ:
                данные[k] = v.strip()
            elif _выглядит_командой(p):
                свободные.append(p)
        else:
            свободные.append(p)
    for ключ in _КЛЮЧИ:
        значение = вход.get(ключ)
        if значение and not данные.get(ключ):
            данные[ключ] = str(значение).strip()
    if свободные:
        з = " | ".join(свободные)
        данные["запрос"] = (данные.get("запрос") + " | " + з) if данные.get("запрос") else з

    если_чтото = bool(данные.get("запрос") or данные.get("методичка")
                      or данные.get("найти") or данные.get("нет"))
    if not если_чтото:
        return {"ошибка": "Напишите задание в поле «задача», например: замени 2023 на 2024"}

    правила, вставки, найти, нет, непонятые = understand_query(данные)
    ответ = {"правила": ["%s=%s" % (a, b) for a, b in правила],
             "вставки": ["%s|%s|%s" % (w, a, t) for w, a, t in вставки],
             "найти": найти, "нет": нет, "непонятые": непонятые}
    if непонятые:
        показ = "; ".join(непонятые[:3]) + ("…" if len(непонятые) > 3 else "")
        ответ["предупреждение"] = ("Не понял часть задания (%d шт.): %s. "
                                   "Понимаю: 'замени X на Y', 'удали X', "
                                   "'вставь после X текст Y', 'проверь что есть X', 'нет X'."
                                   % (len(непонятые), показ))
    return ответ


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
