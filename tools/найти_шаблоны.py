# -*- coding: utf-8 -*-
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Находит Word/Excel/PDF в папке (глубина 1) или принимает один файл, отбрасывая старые результаты прошлых прогонов и временные ~$-файлы Office. Поля: «путь» (папка или файл), «форматы» (через запятую: word,excel,pdf; пусто — все). Пример: путь=C:\\документы\\входящие; форматы=word. В ответе «файлы», «сколько», «пропущено». Справка: вызовите со строкой «помощь».",
    "имя": "найти_шаблоны",
    "что_делает": "Находит Word/Excel/PDF в папке (глубина 2) или одном файле, отбрасывая результаты прошлых прогонов",
    "вход": {"путь": "папка или файл", "форматы": "через запятую: word,excel,pdf; пусто — все"},
    "выход": {"файлы": "список путей", "сколько": "число",
              "пропущено": "сколько кандидатов отброшено (старые результаты, не те форматы)",
              "предупреждение": "замечание по вводу",
              "ошибка": "текст ошибки, если работать не удалось"},
    "english": {
        "инструкция": "Finds Word/Excel/PDF in a folder (depth 1) or accepts a single file, dropping stale results of previous runs and Office ~$ temp files. Fields: «путь» (folder or file), «форматы» (comma-separated: word,excel,pdf; empty — all). Example: путь=C:\\docs\\incoming; форматы=word. In the answer: «файлы», «сколько», «пропущено». Help: call with the string «помощь».",
        "что_делает": "Finds Word/Excel/PDF in a folder (depth 2) or a single file, dropping results of previous runs",
        "вход": {"путь": "folder or file", "форматы": "comma-separated: word,excel,pdf; empty — all"},
        "выход": {"файлы": "list of paths", "сколько": "number",
                  "пропущено": "how many candidates dropped (stale results, wrong formats)",
                  "предупреждение": "note about the input",
                  "ошибка": "error text if it failed to work"}
    }
}

_EXT_ФОРМАТ = {".docx": "word", ".doc": "word",
               ".xlsx": "excel", ".xls": "excel", ".pdf": "pdf"}
_ПОДХОДЯЩИЕ = tuple(_EXT_ФОРМАТ)


def _iter_doc_files(src):
    out = []
    if os.path.isfile(src):
        имя = os.path.basename(src)
        if not имя.startswith("~$") and src.lower().endswith(_ПОДХОДЯЩИЕ):
            out.append(src)
        return out
    if not os.path.isdir(src):
        return None
    for root, dirs, files in os.walk(src):
        if os.path.relpath(root, src).count(os.sep) >= 1:
            dirs[:] = []
            continue
        for fn in files:
            if fn.lower().endswith(_ПОДХОДЯЩИЕ) and not fn.startswith("~$"):
                out.append(os.path.join(root, fn))
    return out


def _filter_formats(files, fmts):
    keep = []
    for f in files:
        fmt = _EXT_ФОРМАТ.get(os.path.splitext(f)[1].lower())
        if fmt in fmts:
            keep.append(f)
    return keep


def _out_dir_for(src, out):
    if out:
        return out
    base = src if os.path.isdir(src) else os.path.dirname(src)
    return os.path.join(base, "изменено")


def _skip_output(files, out_dir, src=None):
    out_abs = os.path.abspath(out_dir).rstrip(os.sep)
    tpl_dir = os.path.abspath(os.path.dirname(src)) if src and os.path.isfile(src) \
        else (os.path.abspath(src) if src and os.path.isdir(src) else None)
    keep = []
    for f in files:
        fa = os.path.abspath(f)
        stem = os.path.splitext(os.path.basename(fa))[0]
        if stem.endswith("_новый"):
            continue
        if fa.startswith(out_abs + os.sep) or os.path.dirname(fa) == out_abs:
            if tpl_dir and os.path.normcase(os.path.dirname(fa)) == os.path.normcase(tpl_dir):
                keep.append(f)
            continue
        keep.append(f)
    return keep


def _форматы(строка):
    if not строка or not str(строка).strip():
        return {"word", "excel", "pdf"}, []
    имена = {"word": "word", "ворд": "word", "docx": "word", "doc": "word",
             "excel": "excel", "эксель": "excel", "xlsx": "excel", "xls": "excel",
             "pdf": "pdf", "пдф": "pdf"}
    out, неизвестные = set(), []
    for ток in re.split(r"[,;+|\s]+", str(строка).lower()):
        ток = ток.strip()
        if not ток:
            continue
        if ток in имена:
            out.add(имена[ток])
        elif ток in ("все", "всё", "all"):
            return {"word", "excel", "pdf"}, []
        else:
            неизвестные.append(ток)
    return (out if out else None), неизвестные


def _выполнить(вход):
    путь = tool_common.срезать_кавычки(вход.get("путь") or "")
    if not путь:
        return {"файлы": [], "сколько": 0, "пропущено": 0, "ошибка": "Путь не указан"}
    if os.path.isfile(путь):
        имя = os.path.basename(путь)
        ext = os.path.splitext(имя)[1].lower()
        if имя.startswith("~$"):
            return {"файлы": [], "сколько": 0, "пропущено": 0,
                    "ошибка": "Это временный файл Word/Excel (%s): данных в нём нет, ищи оригинал рядом" % имя}
        if ext not in _EXT_ФОРМАТ:
            return {"файлы": [], "сколько": 0, "пропущено": 0,
                    "ошибка": "Не работаю с расширением %s: поддерживаю .docx, .doc, .xlsx, .xls, .pdf" % (ext or "(без расширения)")}
        кандидаты = [путь]
    elif os.path.isdir(путь):
        кандидаты = _iter_doc_files(путь) or []
    else:
        return {"файлы": [], "сколько": 0, "пропущено": 0,
                "ошибка": "Путь не существует: %s" % путь}
    fmts, неизвестные = _форматы(вход.get("форматы", ""))
    if fmts is None:
        return {"файлы": [], "сколько": 0, "пропущено": len(кандидаты),
                "ошибка": "Не распознал ни одного формата: %s. Доступно: word (docx/doc), excel (xlsx/xls), pdf" % ", ".join(неизвестные)}
    предупреждение = None
    if неизвестные:
        предупреждение = ("Не распознал форматы: %s. Применил остальные. "
                          "Доступно: word (docx/doc), excel (xlsx/xls), pdf" % ", ".join(неизвестные))
    вывод = _out_dir_for(путь, "")
    файлы = _filter_formats(_skip_output(кандидаты, вывод, путь), fmts)
    ответ = {"файлы": файлы, "сколько": len(файлы), "пропущено": len(кандидаты) - len(файлы)}
    if предупреждение:
        ответ["предупреждение"] = предупреждение
    return ответ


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
    вход = dict(вход or {})
    if kw:
        вход.update(kw)
    try:
        return _выполнить(вход)
    except BaseException as ошибка:
        return {"файлы": [], "сколько": 0, "пропущено": 0,
                "ошибка": "%s: %s" % (type(ошибка).__name__, ошибка)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)