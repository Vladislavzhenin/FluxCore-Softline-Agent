# -*- coding: utf-8 -*-
"""Реестр агентов мультиагентной среды: регистрация агента с описанием его
способностей, поиск исполнителя по способностям, список, проверка живости."""

import datetime
import json
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Реестр агентов среды. Действия: «зарегистрировать» (имя, описание, способности), «найти» (запрос), «список», «жив»/«пинг» (имя). Примеры: действие=зарегистрировать; имя=сканер; описание=ищет файлы; способности=поиск,файлы / действие=найти; запрос=нужно обработать таблицу / действие=жив; имя=сканер. Хранится в реестр_агентов.json рядом с инструментом; битый файл уходит в .bak с «предупреждением». Регистр и пробелы в имени не важны. Справка: вызовите со строкой «помощь».",
    "имя": "реестр_агентов",
    "что_делает": "Ведёт реестр агентов: регистрация с описанием способностей, поиск исполнителя по запросу, список всех, проверка живости (пинг/жив)",
    "вход": {
        "действие": "что сделать: зарегистрировать, найти, список, пинг (жив)",
        "имя": "имя агента (для зарегистрировать и пинг/жив)",
        "описание": "что умеет агент (для зарегистрировать)",
        "способности": "способности через запятую (для зарегистрировать)",
        "запрос": "что нужно (для найти)"
    },
    "выход": {
        "статус": "ок/ошибка",
        "действие": "что выполнено",
        "сообщение": "человекочитаемый итог",
        "предупреждение": "появляется, если файл реестра был повреждён или в старой кодировке",
        "агенты": "список агентов (для найти/список), всего — количество",
    },
    "english": {
        "инструкция": "Agent registry of the environment. Actions: «зарегистрировать» (имя, описание, способности), «найти» (запрос), «список», «жив»/«пинг» (имя). Examples: действие=зарегистрировать; имя=сканер; описание=finds files; способности=поиск,файлы / действие=найти; запрос=need to process a table / действие=жив; имя=сканер. Stored in реестр_агентов.json next to the tool; a damaged file goes to .bak with a «предупреждение». Name case and spaces do not matter. Action names are typed in Russian. Help: call with the string «помощь».",
        "что_делает": "Keeps an agent registry: registration with a description of abilities, finding an executor by query, listing all, liveness check (пинг/жив)",
        "вход": {
            "действие": "what to do: зарегистрировать, найти, список, пинг (жив) (typed in Russian)",
            "имя": "agent name (for зарегистрировать and пинг/жив)",
            "описание": "what the agent can do (for зарегистрировать)",
            "способности": "abilities comma-separated (for зарегистрировать)",
            "запрос": "what is needed (for найти)"
        },
        "выход": {
            "статус": "ок/ошибка",
            "действие": "what was done",
            "сообщение": "human-readable outcome",
            "предупреждение": "appears if the registry file was damaged or in an old encoding",
            "агенты": "list of agents (for найти/список), всего — the count"
        }
    }
}


def _файл():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    return os.path.join(base, "реестр_агентов.json")


def _чистое_имя(имя):
    s = str(имя or "").strip()
    if len(s) >= 2:
        for a, b in (("«", "»"), ('"', '"'), ("'", "'")):
            if s.startswith(a) and s.endswith(b):
                s = s[1:-1].strip()
    return s


def _совпадает(a, b):
    return str(a or "").strip().lower() == str(b or "").strip().lower()


_ПРЕДУПРЕЖДЕНИЕ = ""


def _читать():
    global _ПРЕДУПРЕЖДЕНИЕ
    _ПРЕДУПРЕЖДЕНИЕ = ""
    p = _файл()
    if not os.path.exists(p):
        return []
    raw = None
    for enc in ("utf-8-sig", "cp1251"):
        try:
            with open(p, "r", encoding=enc) as f:
                raw = f.read()
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    if raw is None:
        try:
            os.replace(p, p + ".bak_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
        except OSError:
            pass
        _ПРЕДУПРЕЖДЕНИЕ = ("файл реестра не читается ни в utf-8, ни в cp1251 — "
                           "старая версия сохранена в .bak, реестр начат заново")
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        try:
            os.replace(p, p + ".bak_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
        except OSError:
            pass
        _ПРЕДУПРЕЖДЕНИЕ = ("в файле реестра не JSON — старая версия сохранена в .bak, "
                           "реестр начат заново")
        return []
    if not isinstance(data, dict):
        data = {}
    agents = data.get("агенты")
    if not isinstance(agents, list):
        agents = []
    return agents


def _писать(agents):
    with open(_файл(), "w", encoding="utf-8") as f:
        json.dump({"агенты": agents}, f, ensure_ascii=False, indent=1)


def _оценка(запрос, текст):
    qtok = [w for w in re.findall(r"[0-9a-zа-яё]+", str(запрос or "").lower()) if len(w) >= 3]
    if not qtok:
        return 0
    htok = set(re.findall(r"[0-9a-zа-яё]+", str(текст or "").lower()))
    score = 0
    for w in qtok:
        stem = w[:3]
        if w in htok or any(t.startswith(stem) for t in htok):
            score += 1
    return score


def _способности_список(способности):
    if isinstance(способности, (list, tuple, set)):
        return [str(s).strip() for s in способности if str(s).strip()]
    return [s.strip() for s in re.split(r"[,;|]", str(способности or "")) if s.strip()]


_КАРТА = {"зарегистрировать": ["имя", "описание", "способности"],
          "найти": ["запрос"], "пинг": ["имя"], "жив": ["имя"]}


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ), _КАРТА)


def _выход(результат):
    if _ПРЕДУПРЕЖДЕНИЕ and isinstance(результат, dict):
        результат["предупреждение"] = _ПРЕДУПРЕЖДЕНИЕ
    return результат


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
    if not isinstance(vhod, dict):
        vhod = {}
    return _РАБОТА(**{"действие": vhod.get("действие", ""),
                      "имя": vhod.get("имя", ""),
                      "описание": vhod.get("описание", ""),
                      "способности": vhod.get("способности", ""),
                      "запрос": vhod.get("запрос", "")})


def _РАБОТА(действие="", имя="", описание="", способности="", запрос=""):
    try:
        act = str(действие or "").lower().strip()
        if act in ("жив", "жив ли", "живой"):
            act = "пинг"
        if not act:
            act = "список"
        agents = _читать()
        имя = _чистое_имя(имя)
        if act == "зарегистрировать":
            if not имя:
                return {"статус": "ошибка", "сообщение": "для регистрации укажите поле 'имя'"}
            skills = _способности_список(способности)
            now = datetime.datetime.now().isoformat(timespec="seconds")
            for a in agents:
                if _совпадает(a.get("имя"), имя):
                    a["имя"] = имя
                    a["описание"] = str(описание or a.get("описание", ""))
                    a["способности"] = skills or a.get("способности", [])
                    a["время"] = now
                    try:
                        _писать(agents)
                    except OSError as e:
                        return {"статус": "ошибка",
                                "сообщение": "не удалось сохранить реестр: %s" % str(e)[:120]}
                    return _выход({"статус": "ок", "действие": "зарегистрировать",
                                   "имя": имя, "сообщение": "агент {} обновлён в реестре".format(имя)})
            agents.append({"имя": имя, "описание": str(описание or ""),
                           "способности": skills, "время": now})
            try:
                _писать(agents)
            except OSError as e:
                return {"статус": "ошибка",
                        "сообщение": "не удалось сохранить реестр: %s" % str(e)[:120]}
            return _выход({"статус": "ок", "действие": "зарегистрировать", "имя": имя,
                           "сообщение": "агент {} зарегистрирован".format(имя)})
        if act == "найти":
            if not запрос:
                return {"статус": "ошибка", "сообщение": "для поиска укажите поле 'запрос'"}
            scored = []
            for a in agents:
                blob = " ".join([a.get("имя", ""), a.get("описание", ""),
                                 " ".join(a.get("способности") or [])])
                s = _оценка(запрос, blob)
                if s > 0:
                    scored.append((s, a))
            scored.sort(key=lambda x: -x[0])
            found = [a for s, a in scored]
            ответ = {"статус": "ок", "действие": "найти", "запрос": str(запрос),
                     "найдено": len(found), "агенты": found}
            if not found:
                ответ["сообщение"] = ("по запросу не найдено ни одного агента — "
                                      "проверьте формулировку или способности в реестре")
            return _выход(ответ)
        if act == "список":
            return _выход({"статус": "ок", "действие": "список",
                           "всего": len(agents), "агенты": agents})
        if act == "пинг":
            if not имя:
                return {"статус": "ошибка", "сообщение": "для пинга укажите поле 'имя'"}
            for a in agents:
                if _совпадает(a.get("имя"), имя):
                    a["время"] = datetime.datetime.now().isoformat(timespec="seconds")
                    try:
                        _писать(agents)
                    except OSError as e:
                        return _выход({"статус": "ок", "действие": "пинг", "имя": имя,
                                       "сообщение": "агент {} жив, но время сохранить не удалось: {}".format(имя, str(e)[:80])})
                    return _выход({"статус": "ок", "действие": "пинг", "имя": имя,
                                   "сообщение": "агент {} жив, время обновлено".format(имя)})
            return {"статус": "ошибка", "сообщение": "агент {} не найден в реестре".format(имя)}
        return {"статус": "ошибка",
                "сообщение": "неизвестное действие: {}. Доступно: зарегистрировать, найти, список, пинг (жив)".format(act)}
    except Exception as e:
        return {"статус": "ошибка", "сообщение": "{}: {}".format(type(e).__name__, e)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)