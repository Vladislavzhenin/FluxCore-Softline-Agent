# -*- coding: utf-8 -*-
# Инструмент для FluxCore: план устранения инцидента по его описанию.
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Определяет тип инцидента по тексту (диск, память, сервис, база данных, сертификат) и возвращает план устранения. Поле «инцидент» — текст ИЛИ путь к файлу лога (тогда из лога берётся последняя ошибка). Пример: инцидент=no space left on device. Диагностические шаги можно выполнять сразу; шаги «требует_подтверждения» — только после подтверждения человеком. Справка: вызовите со строкой «помощь».",
    "имя": "план_устранения",
    "что_делает": "Определяет тип инцидента по тексту (диск, память, сервис, база данных, сертификат) и возвращает план устранения: диагностические шаги можно выполнять сразу, изменяющие — только после подтверждения человеком.",
    "вход": {"инцидент": "текст инцидента или путь к файлу лога"},
    "выход": {"тип": "тип инцидента", "план": "список шагов",
              "требует_подтверждения": "шаги с изменяющими действиями",
              "действия_без_подтверждения": "диагностические шаги",
              "совпадений_признаков": "сколько признаков совпало",
              "последняя_ошибка": "последняя ERROR-строка лога (если дан путь)",
              "примечание": "напоминание о подтверждении",
              "ошибка": "текст ошибки, если работать не удалось"},
    "english": {
        "инструкция": "Identifies the incident type from the text (disk, memory, service, database, certificate) and returns a remediation plan. Field «инцидент» is text OR a path to a log file (then the last error is taken from the log). Example: инцидент=no space left on device. Diagnostic steps can be run right away; steps marked «требует_подтверждения» — only after a human confirms. Help: call with the string «помощь».",
        "что_делает": "Identifies the incident type from the text (disk, memory, service, database, certificate) and returns a remediation plan: diagnostic steps can run right away, changing steps only after human confirmation.",
        "вход": {"инцидент": "incident text or a path to a log file"},
        "выход": {
            "тип": "incident type",
            "план": "list of steps",
            "требует_подтверждения": "steps with changing actions",
            "действия_без_подтверждения": "diagnostic steps",
            "совпадений_признаков": "how many signs matched",
            "последняя_ошибка": "last ERROR line of the log (if a path was given)",
            "примечание": "reminder about confirmation",
            "ошибка": "error text if it failed to work"
        }
    }
}

RE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}")

ТИПЫ = {
    "база_данных": ["баз", "подключ", "sql", "postgres", "mysql", "таймаут", "connection"],
    "сервис_недоступен": ["сервис", "служб", "недоступ", "404", "502", "503", "timeout"],
    "диск": ["диск", "место", "no space", "disk", "full"],
    "память": ["памят", "oom", "out of memory", "memory"],
    "сертификат": ["сертифик", "ssl", "tls", "certificate", "cert"],
}

ПЛАНЫ = {
    "база_данных": [
        "Проверить, запущен ли сервис базы данных",
        "Проверить параметры подключения (хост, порт, логин)",
        "Проверить свободное место на сервере базы данных",
        "Перезапустить сервис базы данных",
    ],
    "сервис_недоступен": [
        "Проверить, отвечает ли сервис на запросы",
        "Проверить логи сервиса на ошибки запуска",
        "Перезапустить сервис",
    ],
    "диск": [
        "Проверить заполненность диска",
        "Найти самые большие файлы и логи",
        "Очистить старые логи и временные файлы",
    ],
    "память": [
        "Проверить потребление памяти процессами",
        "Найти процесс-рекордсмен по памяти",
        "Перезапустить процесс с утечкой памяти",
    ],
    "сертификат": [
        "Проверить срок действия сертификата",
        "Проверить цепочку доверия",
        "Обновить сертификат",
    ],
    "общий": [
        "Собрать подробности инцидента",
        "Проверить последние изменения в системе",
        "Передать дежурному инженеру на разбор",
    ],
}

СБОР = "собрать данные для диагностики"
ПОДТВ = "только после подтверждения человеком"
СЛОВА_ПОДТВ = ("Перезапустить", "Очистить", "Обновить")


def _читать_лог(путь):
    for enc in ("utf-8-sig", "cp1251"):
        try:
            with open(путь, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
        except Exception:
            return ""
    with open(путь, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _last_error_text(path):
    content = _читать_лог(path)
    last_err, last_any = "", ""
    for ln in content.splitlines():
        if not ln.strip():
            continue
        if re.search(r"ERROR|CRITICAL|ошибка", ln, re.IGNORECASE):
            t = RE_TIME.sub("", ln)
            t = re.sub(r"ERROR|CRITICAL", "", t, flags=re.IGNORECASE)
            last_err = t.strip(" \t-|:,")
        last_any = ln.strip()
    return last_err if last_err else RE_TIME.sub("", last_any).strip(" \t-|:,")


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


def _выполнить(вход):
    text = ""
    if isinstance(вход, dict):
        for key in ("инцидент", "текст", "описание", "сообщение"):
            if вход.get(key):
                text = tool_common.срезать_кавычки(вход.get(key))
                break
    elif isinstance(вход, str):
        text = tool_common.срезать_кавычки(вход)
    if not text:
        return {"ошибка": "Не задан инцидент. Укажите текст инцидента в параметре 'инцидент'."}
    ошибка_лога = ""
    if os.path.isfile(text):
        deeper = _last_error_text(text)
        if deeper:
            ошибка_лога = deeper
            text = deeper
    low = text.lower()
    scores = {}
    for tname, keys in ТИПЫ.items():
        s = 0
        for k in keys:
            if k[:3] in low:
                s += 1
        scores[tname] = s
    best = max(scores, key=lambda t: scores[t])
    if scores[best] == 0:
        best = "общий"
    plan = ПЛАНЫ.get(best, ПЛАНЫ["общий"])
    ответ = {
        "тип": best,
        "совпадений_признаков": scores.get(best, 0),
        "план": plan,
        "разрешённые_действия": [СБОР],
        "требует_подтверждения": [p + " (" + ПОДТВ + ")" for p in plan
                                  if any(p.startswith(w) or w in p for w in СЛОВА_ПОДТВ)],
        "действия_без_подтверждения": [p for p in plan if not any(w in p for w in СЛОВА_ПОДТВ)],
        "примечание": "Изменяющие действия выполняются " + ПОДТВ,
    }
    if ошибка_лога:
        ответ["последняя_ошибка"] = ошибка_лога
    return ответ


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
        return {"ошибка": "Не удалось построить план: %s: %s" % (type(ошибка).__name__, ошибка)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)