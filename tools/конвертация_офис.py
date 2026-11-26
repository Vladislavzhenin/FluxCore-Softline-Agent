# -*- coding: utf-8 -*-
import os

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Конвертирует старые .doc/.xls и PDF в .docx/.xlsx через установленный Microsoft Office (нужен pywin32). Поля: «файлы» (пути через «|», кавычки можно не убирать), «папка_вывода» (необязательно; по умолчанию — подпапка «конвертировано»). Пример: файлы=C:\\док\\акт.doc|C:\\док\\таб.xls. Оригиналы не трогает; если имя занято — добавляет _1, _2. На машине без Office вернёт понятную ошибку с советом. Справка: вызовите со строкой «помощь».",
    "имя": "конвертация_офис",
    "что_делает": "Конвертирует старые .doc/.xls и PDF в .docx/.xlsx через установленный Office; оригиналы не трогает",
    "вход": {"файлы": "пути через |, можно с кавычками",
             "папка_вывода": "необязательно: куда класть результаты; по умолчанию — подпапка «конвертировано» рядом с каждым файлом"},
    "выход": {"готовые": "список новых путей", "ошибки": "список сообщений",
              "ошибка": "текст, только если совсем не так (например, файлы не указаны)"},
    "english": {
        "инструкция": "Converts legacy .doc/.xls and PDF into .docx/.xlsx through installed Microsoft Office (pywin32 required). Fields: «файлы» (paths separated by «|», quotes may stay), «папка_вывода» (optional; default — subfolder «конвертировано»). Example: файлы=C:\\doc\\act.doc|C:\\doc\\table.xls. Originals are untouched; if a name is taken, _1, _2 are appended. On a machine without Office it returns a clear error with advice. Help: call with the string «помощь».",
        "что_делает": "Converts legacy .doc/.xls and PDF into .docx/.xlsx via installed Office; originals are untouched",
        "вход": {
            "файлы": "paths separated by |, quotes allowed",
            "папка_вывода": "optional: where to put results; default — subfolder «конвертировано» next to each file"
        },
        "выход": {
            "готовые": "list of new paths",
            "ошибки": "list of messages",
            "ошибка": "text, only if it went completely wrong (e.g. no files given)"
        }
    }
}


def _чистка(путь):
    return tool_common.срезать_кавычки(путь)


def _цели(сырье):
    if isinstance(сырье, list):
        сырье = "|".join(str(x) for x in сырье)
    return [x for x in (_чистка(p) for p in str(сырье or "").split("|")) if x]


def _имя_свободное(путь):
    if not os.path.exists(путь):
        return путь
    каталог, имя = os.path.split(путь)
    stem, ext = os.path.splitext(имя)
    for i in range(1, 1000):
        проба = os.path.join(каталог, "%s_%d%s" % (stem, i, ext))
        if not os.path.exists(проба):
            return проба
    return путь


def _convert(файлы, папка_вывода, готовые, ошибки):
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        ошибки.append("нет модуля pywin32: выполни «pip install pywin32», "
                      "либо конвертируй файлы вручную (открыть в Word/Excel → "
                      "Сохранить как → новый формат)")
        return
    try:
        pythoncom.CoInitialize()
    except Exception:
        pass

    def _run(app_name, batch, fmt, ext, what):
        app = None
        try:
            app = win32com.client.DispatchEx(app_name)
            app.Visible = False
            app.DisplayAlerts = 0
        except Exception as e:
            текст = str(e)
            низ = текст.lower()
            if "class" in низ or "класс" in низ or "invalid" in низ:
                ошибки.append("%s не запустился — похоже, Office не установлен или установлен не полностью. "
                              "Альтернатива: открыть файл и «Сохранить как» в новом формате" % what)
            else:
                ошибки.append("%s недоступен для конвертации: %s" % (what, текст[:120]))
            return
        try:
            for f in batch:
                каталог = папка_вывода or os.path.join(os.path.dirname(os.path.abspath(f)), "конвертировано")
                try:
                    os.makedirs(каталог, exist_ok=True)
                except OSError as e:
                    ошибки.append("не смог создать папку вывода: %s" % e)
                    return
                stem = os.path.splitext(os.path.basename(f))[0]
                dst = os.path.join(каталог, stem + ext)
                dst = _имя_свободное(dst)
                try:
                    obj = (app.Documents.Open(os.path.abspath(f)) if fmt == 16
                           else app.Workbooks.Open(os.path.abspath(f)))
                    obj.SaveAs(os.path.abspath(dst), fmt)
                    obj.Close(False)
                    готовые.append(dst)
                except Exception as e:
                    ошибки.append("%s — не смог конвертировать: %s" %
                                  (os.path.basename(f), str(e)[:120]))
        finally:
            try:
                app.Quit()
            except Exception:
                pass

    need_word = [f for f in файлы if f.lower().endswith((".doc", ".pdf"))]
    need_excel = [f for f in файлы if f.lower().endswith(".xls")]
    if need_word:
        _run("Word.Application", need_word, 16, ".docx", "Word")
    if need_excel:
        _run("Excel.Application", need_excel, 51, ".xlsx", "Excel")


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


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
    вход = dict(вход or {}) or dict(kw)
    файлы = _цели(вход.get("файлы") or "")
    папка_вывода = _чистка(вход.get("папка_вывода") or "")
    if not файлы:
        return {"готовые": [], "ошибки": [],
                "ошибка": "Не указаны файлы. Поле «файлы» — пути через |, например: C:\\договор.doc | C:\\таблица.xls"}
    готовые, ошибки = [], []
    word, excel = [], []
    for f in файлы:
        if not os.path.isfile(f):
            ошибки.append("файл не существует: %s" % f)
            continue
        нижнее = f.lower()
        if нижнее.endswith(".docx") or нижнее.endswith(".xlsx"):
            ошибки.append("%s — уже в новом формате, конвертировать не нужно" % os.path.basename(f))
        elif нижнее.endswith((".doc", ".pdf")):
            word.append(f)
        elif нижнее.endswith(".xls"):
            excel.append(f)
        else:
            ошибки.append("%s — не конвертирую: поддерживаю .doc, .xls и .pdf" % os.path.basename(f))
    if word or excel:
        _convert(word + excel, папка_вывода, готовые, ошибки)
    return {"готовые": готовые, "ошибки": ошибки}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)