# -*- coding: utf-8 -*-
"""Маршрут корпоративного процесса: по результату проверки правил
определяет следующий шаг - согласовано, на доработку или эскалация."""

import json
import os

import tool_common

ОПИСАНИЕ = {
    "инструкция": "По результату проверки_правил определяет следующий шаг: «согласовано», «на доработку» или «эскалация». Поле «результат_проверки» — JSON, словарь или путь к файлу (можно прямо передать ответ проверка_правил). Необязательно «правила» — правила процесса. Пример: результат_проверки={«пройдено»: false, «нарушения»: [«нет даты»]}. В ответе: «следующий_шаг», «получатель», «основание» и готовая строка «запись» для журнал_действий. Справка: вызовите со строкой «помощь».",
    "имя": "маршрут_процесса",
    "что_делает": "Определяет следующий шаг корпоративного процесса по результату проверки правил: согласовано, на доработку или эскалация руководителю.",
    "вход": {
        "результат_проверки": "результат инструмента проверка_правил (JSON, словарь или путь к файлу)",
        "правила": "необязательно: правила процесса (JSON или путь к файлу)"
    },
    "выход": {
        "статус": "ок или ошибка",
        "пройдено": "прошла ли проверка правил",
        "нарушения": "список нарушений из результата проверки",
        "следующий_шаг": "согласовано, на доработку или эскалация",
        "получатель": "подписант, исполнитель или руководитель",
        "основание": "почему принято такое решение",
        "запись": "готовая строка для журнала_действий",
        "сообщение": "текст ошибки (если статус=ошибка)"
    },
    "english": {
        "инструкция": "Based on the результат of проверка_правил decides the next step: «согласовано», «на доработку» or «эскалация». Field «результат_проверки» — JSON, dict or file path (you can pass the проверка_правил answer directly). Optional «правила» — process rules. Example: результат_проверки={«пройдено»: false, «нарушения»: [«нет даты»]}. In the answer: «следующий_шаг», «получатель», «основание» and a ready «запись» string for журнал_действий. Help: call with the string «помощь».",
        "что_делает": "Decides the next step of a corporate process from the rule-check result: approved, for rework, or escalation to the manager.",
        "вход": {
            "результат_проверки": "result of the проверка_правил tool (JSON, dict or file path)",
            "правила": "optional: process rules (JSON or file path)"
        },
        "выход": {
            "статус": "ок or ошибка",
            "пройдено": "whether the rule check passed",
            "нарушения": "list of violations from the check result",
            "следующий_шаг": "согласовано, на доработку or эскалация",
            "получатель": "signatory, executor or manager",
            "основание": "why this decision was made",
            "запись": "ready string for журнал_действий",
            "сообщение": "error text (if статус=ошибка)"
        }
    }
}

_КАВЫЧКИ = "\"'«»„“"


def _срезать_кавычки(текст):
    return tool_common.срезать_кавычки(текст)


def _число(значение):
    if isinstance(значение, bool):
        return None
    if isinstance(значение, (int, float)):
        return float(значение)
    s = str(значение or "").strip().replace(" ", "").replace("\u00a0", "")
    if not s:
        return None
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _да_нет(значение):
    if isinstance(значение, str):
        return значение.strip().lower() not in ("", "нет", "false", "0", "ошибка", "не пройдено")
    return bool(значение)


def _json_load(src, что):
    if isinstance(src, dict):
        return src
    if isinstance(src, list):
        return src
    if isinstance(src, str) and src.strip():
        s = _срезать_кавычки(src)
        if os.path.exists(s):
            try:
                with open(s, "r", encoding="utf-8-sig") as f:
                    return json.load(f)
            except Exception as e:
                raise ValueError("файл %s найден, но внутри не JSON: %s" % (s, e))
        try:
            return json.loads(s)
        except Exception:
            raise ValueError("не удалось разобрать %s: передайте JSON-строку, словарь или путь к файлу" % что)
    return {}


def _нарушения_из(res):
    сырьё = res.get("нарушения")
    if сырьё is None:
        сырьё = res.get("ошибки")
    if сырьё is None:
        return []
    if isinstance(сырьё, str):
        сырьё = [сырьё] if сырьё.strip() else []
    elif isinstance(сырьё, (list, tuple)):
        сырьё = list(сырьё)
    else:
        сырьё = [str(сырьё)]
    сырьё = [v for v in сырьё if v is not None]
    return [str(v).strip() for v in сырьё if str(v).strip()]


_КАРТА = {"": ["результат_проверки", "правила"]}


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ), _КАРТА)


def run(*args, **kwargs):
    _д = {}
    for _a in args:
        if isinstance(_a, dict):
            _д.update(_a)
        elif isinstance(_a, str) and _a.strip():
            _д.update(_РАЗБОР_СТРОКИ(_a))
    if kwargs:
        _д.update(kwargs)
    return _РАБОТА(_д.get("результат_проверки", ""), _д.get("правила", ""))


def _РАБОТА(результат_проверки="", правила=""):
    try:
        res = _json_load(результат_проверки, "результат_проверки")
        if not isinstance(res, dict) or not res:
            return {"статус": "ошибка",
                    "сообщение": "нет результата проверки: передайте JSON-строку, словарь или путь к файлу"}
        rules = _json_load(правила, "правила")
        passed = _да_нет(res.get("пройдено", res.get("ок", False)))
        violations = _нарушения_из(res)
        data = res.get("данные") if isinstance(res.get("данные"), dict) else {}
        if passed:
            total = _число(data.get("сумма"))
            limit = _число(rules.get("порог_эскалации"))
            if total is not None and limit is not None and total > limit:
                nxt = "эскалация"
                who = "руководитель"
                why = "сумма {} выше порога согласования {}".format(data.get("сумма"), rules.get("порог_эскалации"))
            else:
                nxt = "согласовано"
                who = "подписант"
                why = "проверка пройдена, нарушений нет"
            note = "Шаг: {}. Ответственный: {}. {}".format(nxt, who, why)
            return {"статус": "ок", "пройдено": True, "нарушения": [],
                    "следующий_шаг": nxt, "получатель": who, "основание": why, "запись": note}
        low = [v.lower() for v in violations]
        critical = [v for v, l in zip(violations, low)
                    if "обязательн" in l or "формат" in l or "битые" in l]
        limits = [v for v in violations if v not in critical]
        if critical:
            nxt = "на доработку"
            who = "исполнитель"
            why = "есть критичные нарушения: " + "; ".join(critical)
        elif limits:
            nxt = "эскалация"
            who = "руководитель"
            why = "требуется решение по лимитам: " + "; ".join(limits)
        else:
            nxt = "на доработку"
            who = "исполнитель"
            why = "проверка не пройдена: " + ("; ".join(violations) if violations else "нет деталей")
        note = "Шаг: {}. Ответственный: {}. {}".format(nxt, who, why)
        return {"статус": "ок", "пройдено": False, "нарушения": violations,
                "следующий_шаг": nxt, "получатель": who, "основание": why, "запись": note}
    except ValueError as e:
        return {"статус": "ошибка", "сообщение": str(e)}
    except Exception as e:
        return {"статус": "ошибка", "сообщение": "{}: {}".format(type(e).__name__, e)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)