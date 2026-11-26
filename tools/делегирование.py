# -*- coding: utf-8 -*-
"""Делегирование задач между агентами: передать задачу, взять в работу,
завершить с результатом, посмотреть статус и свои задачи. Хранение - JSON."""

import datetime
import json
import os
import shutil

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Передача задач между агентами. Действия: «передать» (от, кому, задача), «взять» (номер, кем), «завершить» (номер, кем, результат), «статус» (номер), «мои» (кем). Пример: действие=передать; от=Руководитель; кому=Аналитик; задача=Сделать отчёт по продажам за март. Статусы: новая → в работе → завершена. Номер можно писать с «№». Справка: вызовите со строкой «помощь».",
    "имя": "делегирование",
    "что_делает": "Механизм передачи задач между агентами: агент отправляет задачу другому, тот берёт её в работу и возвращает результат. Статусы: новая, в работе, завершена. Хранение - файл задачи_агентов.json рядом с инструментом.",
    "вход": {
        "действие": "что сделать: передать, взять, завершить, статус, мои",
        "от": "имя агента-отправителя (для передать)",
        "кому": "кому передать задачу (для передать)",
        "задача": "что нужно сделать (для передать)",
        "номер": "номер задачи (для взять, завершить, статус)",
        "кем": "кто берёт, завершает или смотрит задачи (для взять, завершить, мои)",
        "результат": "итог работы (для завершить)"
    },
    "english": {
        "инструкция": "Passing tasks between agents. Actions (typed in Russian): «передать» (от, кому, задача), «взять» (номер, кем), «завершить» (номер, кем, результат), «статус» (номер), «мои» (кем). Example: действие=передать; от=Руководитель; кому=Аналитик; задача=Prepare a sales report for March. Statuses: new → in progress → completed. The task number may start with «№». Help: call with the string «помощь».",
        "что_делает": "Mechanism for passing tasks between agents: one agent hands a task to another, who takes it up and returns the result. Statuses: new, in progress, completed. Data is stored in задачи_агентов.json next to the tool.",
        "вход": {
            "действие": "what to do: передать, взять, завершить, статус, мои (typed in Russian)",
            "от": "sending agent name (for передать)",
            "кому": "agent to receive the task (for передать)",
            "задача": "what needs to be done (for передать)",
            "номер": "task number (for взять, завершить, статус)",
            "кем": "who takes, completes or lists tasks (for взять, завершить, мои)",
            "результат": "work result (for завершить)"
        }
    }
}


def _файл():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    return os.path.join(base, "задачи_агентов.json")


def _читать():
    p = _файл()
    if os.path.exists(p):
        data = None
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (ValueError, OSError):
            data = None
        if data is None or not isinstance(data, list):
            try:
                shutil.copyfile(p, p + ".bak")
            except OSError:
                pass
            data = []
    else:
        data = []
    return data


def _писать(tasks):
    with open(_файл(), "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)


def _найти(tasks, num):
    for t in tasks:
        if t.get("номер") == num:
            return t
    return None


def _номер_из(значение):
    цифры = "".join(ch for ch in str(значение or "") if ch.isdigit())
    return int(цифры) if цифры else None


_КАРТА = {"передать": ["от", "кому", "задача"], "взять": ["номер", "кем"],
          "завершить": ["номер", "кем", "результат"], "статус": ["номер"], "мои": ["кем"]}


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
    return _РАБОТА(**{"действие": _д.get("действие", ""), "от": _д.get("от", ""),
                      "кому": _д.get("кому", ""), "задача": _д.get("задача", ""),
                      "номер": _д.get("номер", ""), "кем": _д.get("кем", ""),
                      "результат": _д.get("результат", "")})


def _РАБОТА(действие="", от="", кому="", задача="", номер="", кем="", результат=""):
    try:
        act = str(действие or "").lower().strip() or "мои"
        tasks = _читать()
        if act == "передать":
            if not от or not кому or not задача:
                return {"статус": "ошибка",
                        "сообщение": "для передачи нужны поля 'от', 'кому' и 'задача'"}
            num = (max((t.get("номер", 0) for t in tasks), default=0)) + 1
            item = {"номер": num, "от": str(от), "кому": str(кому), "задача": str(задача),
                    "статус": "новая", "результат": "",
                    "время": datetime.datetime.now().isoformat(timespec="seconds")}
            tasks.append(item)
            _писать(tasks)
            return {"статус": "ок", "действие": "передать", "номер": num,
                    "сообщение": "задача {} передана: {} -> {}".format(num, от, кому)}
        if act == "статус":
            num = _номер_из(номер)
            if num is None:
                return {"статус": "ошибка", "сообщение": "укажите номер задачи в поле 'номер'"}
            t = _найти(tasks, num)
            if not t:
                return {"статус": "ошибка", "сообщение": "задача {} не найдена".format(num)}
            return {"статус": "ок", "действие": "статус", "задача": t}
        if act == "взять":
            num = _номер_из(номер)
            if num is None:
                return {"статус": "ошибка", "сообщение": "укажите номер задачи в поле 'номер'"}
            t = _найти(tasks, num)
            if not t:
                return {"статус": "ошибка", "сообщение": "задача {} не найдена".format(num)}
            if t.get("статус") == "завершена":
                return {"статус": "ошибка", "сообщение": "задача {} уже завершена".format(num)}
            было = t.get("исполнитель")
            t["статус"] = "в работе"
            if кем:
                t["исполнитель"] = str(кем)
            t["время"] = datetime.datetime.now().isoformat(timespec="seconds")
            _писать(tasks)
            сообщение = "задача {} взята в работу".format(num)
            if было:
                сообщение += " (раньше исполнитель: {})".format(было)
            return {"статус": "ок", "действие": "взять", "номер": num,
                    "сообщение": сообщение}
        if act == "завершить":
            num = _номер_из(номер)
            if num is None:
                return {"статус": "ошибка", "сообщение": "укажите номер задачи в поле 'номер'"}
            t = _найти(tasks, num)
            if not t:
                return {"статус": "ошибка", "сообщение": "задача {} не найдена".format(num)}
            if t.get("статус") == "завершена":
                return {"статус": "ошибка", "сообщение": "задача {} уже завершена".format(num)}
            t["статус"] = "завершена"
            t["результат"] = str(результат or "выполнено")
            t["время"] = datetime.datetime.now().isoformat(timespec="seconds")
            _писать(tasks)
            return {"статус": "ок", "действие": "завершить", "номер": num,
                    "результат": t["результат"]}
        if act == "мои":
            who = str(кем or кому)
            if not who:
                return {"статус": "ошибка", "сообщение": "укажите агента в поле 'кем' или 'кому'"}
            mine = [t for t in tasks if t.get("кому") == who or t.get("исполнитель") == who]
            mine.sort(key=lambda t: t.get("номер", 0))
            active = [t for t in mine if t.get("статус") != "завершена"]
            return {"статус": "ок", "действие": "мои", "агент": who,
                    "всего": len(mine), "активных": len(active), "задачи": mine}
        return {"статус": "ошибка",
                "сообщение": "неизвестное действие: {}. Доступно: передать, статус, взять, завершить, мои".format(act)}
    except Exception as e:
        return {"статус": "ошибка", "сообщение": "{}: {}".format(type(e).__name__, e)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)