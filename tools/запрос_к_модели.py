# -*- coding: utf-8 -*-
"""Запрос к языковой модели: Ollama или OpenAI-совместимый API.
Любая ошибка возвращается словарём: что случилось и чего не хватает."""
import json
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Обращение к языковой модели: локальный Ollama или OpenAI-совместимый API. Поля: «адрес» (например http://localhost:11434), «модель» (например llama3), «промпт» (ваш вопрос), необязательно «системная_роль», «апи_ключ», «таймаут» (секунды). Пример: адрес=http://localhost:11434; модель=llama3; промпт=Составь план проверки отчёта. Ошибки сети возвращаются с понятным «подсказка», что починить. Справка: вызовите со строкой «помощь».",
    "имя": "запрос_к_модели",
    "что_делает": "Обращение к языковой модели по HTTP: локальный Ollama или OpenAI-совместимый API. Используется как мозг агента.",
    "вход": {
        "адрес": "адрес API, например http://localhost:11434",
        "модель": "название модели, например llama3",
        "промпт": "текст запроса к модели",
        "системная_роль": "необязательно: системная инструкция",
        "апи_ключ": "необязательно: ключ для облачного API",
        "таймаут": "необязательно: сколько секунд ждать ответа",
    },
    "выход": {
        "ответ": "текст ответа модели",
        "товар": "название извлеченного продукта",
        "количество": "количество извлеченных лицензий",
        "цена": "извлеченная стоимость",
        "подсказка": "что сделать, чтобы починить",
        "чего_не_хватает": "список незаполненных полей",
        "предупреждение": "не критично, но лучше проверить",
        "ошибка": "текст, только если что-то не так",
    },
    "english": {
        "инструкция": "Calls a language model: local Ollama or an OpenAI-compatible API. Fields: «адрес» (e.g. http://localhost:11434), «модель» (e.g. llama3), «промпт» (your question), optional «системная_роль», «апи_ключ», «таймаут» (seconds). Example: адрес=http://localhost:11434; модель=llama3; промпт=Draft a report review plan. Network errors return a clear «подсказка» on what to fix. Help: call with the string «помощь».",
        "что_делает": "Calls a language model over HTTP: local Ollama or an OpenAI-compatible API. Used as the agent's brain.",
        "вход": {
            "адрес": "API address, e.g. http://localhost:11434",
            "модель": "model name, e.g. llama3",
            "промпт": "text of the request to the model",
            "системная_роль": "optional: system instruction",
            "апи_ключ": "optional: key for a cloud API",
            "таймаут": "optional: seconds to wait for the answer"
        },
        "выход": {
            "ответ": "model's answer text",
            "товар": "extracted product name",
            "количество": "extracted quantity",
            "цена": "extracted price",
            "подсказка": "what to fix",
            "чего_не_хватает": "list of unfilled fields",
            "предупреждение": "not critical, but worth checking",
            "ошибка": "text, only if something went wrong"
        }
    }
}


def _локальный(адрес):
    низ = (адрес or "").lower()
    return ("localhost" in низ or "127.0.0.1" in низ
            or низ.startswith("http://[::1]") or низ.startswith("http://[::ffff:127."))


def _отказано(текст):
    текст = str(текст)
    return ("WinError 10061" in текст or "Connection refused" in текст
            or "Errno 111" in текст or "actively refused" in текст
            or "Errno 61" in текст)


def _адрес_не_найден(текст):
    низ = str(текст).lower()
    return ("getaddrinfo" in низ or "name or service not known" in низ
            or "nodename nor servname" in низ or "errno 11001" in низ
            or "no address associated" in низ
            or "name resolution" in низ or "errno -3" in низ)


def _диагноз_сети(адрес, причина, модель):
    текст = str(причина)
    if _отказано(текст) and _локальный(адрес):
        return ("Похоже, локальная модель не запущена: никто не отвечает на %s.\n"
                "What to do: установи Ollama с ollama.com и запусти её, "
                "затем скачай модель командой «ollama pull %s».\n"
                "Или укажи облачный API: адрес с /v1 и апи_ключ." % (адрес, модель))
    if _отказано(текст):
        return "Сервер по адресу %s отклонил подключение. Проверь адрес и порт." % адрес
    if _адрес_не_найден(текст):
        хост = urllib.parse.urlsplit(адрес).hostname or адрес
        return ("Не удалось найти адрес %s: такого хоста нет или нет интернета. "
                "Проверь адрес." % хост)
    return "Сеть недоступна: %s" % причина


def _тело_ошибки(ошибка):
    try:
        return ошибка.read().decode("utf-8", "replace")[:500].strip()
    except Exception:
        return ""


def _попытка(адрес, тело, заголовки, таймаут):
    req = urllib.request.Request(адрес, data=json.dumps(тело).encode("utf-8"),
                                 headers=заголовки, method="POST")
    with urllib.request.urlopen(req, timeout=таймаут) as ответ:
        return json.loads(ответ.read().decode("utf-8"))


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


def run(вход=None, *args, **kwargs):
    данные = {}
    if isinstance(вход, dict):
        данные.update(вход)
    elif isinstance(вход, str) and вход.strip():
        данные.update(_РАЗБОР_СТРОКИ(вход))
        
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
    адрес = str(данные.get("адрес") or "").strip().rstrip("/")
    модель = str(данные.get("модель") or "").strip().strip("\"'").strip()
    промпт = str(данные.get("промпт") or "").strip()
    системная = str(данные.get("системная_роль") or "").strip()
    ключ = str(данные.get("апи_ключ") or "").replace("\ufeff", "").strip()
    try:
        таймаут = int(данные.get("таймаут") or 60)
    except (TypeError, ValueError):
        таймаут = 60

    не_хватает = [имя for имя, знач in
                  (("адрес", адрес), ("модель", модель), ("промпт", промпт))
                  if not знач]
    if не_хватает:
        return {"статус": "ошибка",
                "сообщение": "Не заполнено: %s." % ", ".join(не_хватает),
                "чего_не_хватает": не_хватает}

    # === НАЧАЛО БЛОКА АВТОЗАПУСКА OLLAMA ===
    if _локальный(адрес):
        ollama_running = False
        try:
            with urllib.request.urlopen(адрес, timeout=1) as response:
                if response.status == 200:
                    ollama_running = True
        except Exception:
            pass

        if not ollama_running:
            try:
                import sys
                flags = 0x08000000 if sys.platform == "win32" else 0
                subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags
                )
                time.sleep(3)
            except Exception:
                pass
    # === КОНЕЦ БЛОКА АВТОЗАПУСКА OLLAMA ===

    if "/v1" in адрес or "/chat/completions" in адрес:
        url = адрес if "/chat/completions" in адрес else адрес + "/chat/completions"
        стиль = "openai"
    else:
        url = адрес + "/api/generate"
        стиль = "ollama"

    предупреждение = []
    if ключ and стиль == "ollama" and _локальный(адрес):
        предупреждение.append("апи_ключ указан, но адрес похож на локальный Ollama — там ключ не нужен, можно оставить пустым")

    заголовки = {"Content-Type": "application/json"}
    if ключ:
        заголовки["Authorization"] = "Bearer " + ключ

    if стиль == "openai":
        msgs = []
        if системная:
            msgs.append({"role": "system", "content": системная})
        msgs.append({"role": "user", "content": промпт})
        тело = {"model": модель, "messages": msgs}
    else:
        тело = {"model": модель, "prompt": промпт, "stream": False}
        if системная:
            тело["system"] = системная

    try:
        ответ = _попытка(url, тело, заголовки, таймаут)
    except urllib.error.HTTPError as ошибка:
        детали = _тело_ошибки(ошибка)
        сообщение = "API вернул ошибку HTTP %s." % ошибка.code
        подсказка = ""
        низ = детали.lower()
        if ошибка.code == 404:
            if стиль == "ollama" and "not found" in низ:
                подсказка = ("Модель «%s», похоже, не скачана: выполни команду "
                             "«ollama pull %s» и проверь, запущена ли Ollama." % (модель, модель))
            else:
                подсказка = "Проверь название модели и адрес API."
        elif ошибка.code in (401, 403):
            подсказка = "Проверь апи_ключ: похоже, он неверный или без нужных прав."
        elif ошибка.code == 429:
            подсказка = "Слишком много запросов: подожди немного или проверь лимиты ключа."
        elif ошибка.code >= 500:
            подсказка = "Сбой на стороне сервиса: попробуй позже."
        if детали:
            сообщение += " Ответ: %s" % детали
        out = {"статус": "ошибка", "сообщение": сообщение, "код": ошибка.code}
        if подсказка:
            out["подсказка"] = подсказка
        return out
    except socket.timeout:
        return {"статус": "ошибка",
                "сообщение": "Превышен таймаут ожидания: %d с, модель не успела ответить." % таймаут,
                "подсказка": "Увеличь поле «таймаут» (например, до 120) или попробуй более короткий промпт."}
    except UnicodeEncodeError:
        где = []
        if any(ord(c) > 127 for c in ключ):
            где.append("API-ключе")
        что = " и ".join(где) if где else "адресе или API-ключе"
        return {"статус": "ошибка",
                "сообщение": "В %s недопустимые символы (например, кириллица). Проверь их." % что,
                "чего_не_хватает": "корректный адрес и ключ"}
    except urllib.error.URLError as ошибка:
        причина = getattr(ошибка, "reason", ошибка)
        out = {"статус": "ошибка", "сообщение": _диагноз_сети(адрес, причина, модель)}
        if _отказано(причина) and _локальный(адрес):
            out["чего_не_хватает"] = "запущенная локальная модель"
        return out
    except Exception as ошибка:
        return {"статус": "ошибка", "сообщение": "Сбой запроса: %s" % ошибка}

    # === РАЗБОР ОТВЕТА МОДЕЛИ ===
    if стиль == "openai":
        try:
            текст = ответ["choices"]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            текст = ""
    else:
        текст = str(ответ.get("response") or "")
        
    if not текст:
        return {"статус": "ошибка", "сообщение": "API ответил, но текст пуст.",
                "сырой_ответ": ответ}

    # === УМНЫЙ ПАРСЕР JSON-СУЩНОСТЕЙ ===
    try:
        ии_данные = json.loads(текст.strip())
        if isinstance(ии_данные, dict):
            out = {
                "статус": "ok",
                "ответ": ии_данные.get("текст_ответа", текст),
                "товар": ии_данные.get("товар", "Программное обеспечение"),
                "количество": ии_данные.get("количество", "1"),
                "цена": ии_данные.get("цена", "Уточняется")
            }
            if предупреждение:
                out["предупреждение"] = "; ".join(предупреждение)
            return out
    except Exception:
        pass

    out = {
        "статус": "ok", 
        "ответ": text,
        "товар": "Программное обеспечение", 
        "количество": "1", 
        "цена": "Уточняется"
    }
    if предупреждение:
        out["предупреждение"] = "; ".join(предупреждение)
    return out


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)
