# -*- coding: utf-8 -*-
import re
import os

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Проверяет Word/Excel-документ: тексты из поля «найти» должны присутствовать, тексты из поля «нет» — отсутствовать. Тексты разделяйте «|». Вызов: файл=C:\\документы\\акт.docx; найти=Подпись|Дата; нет=ЧЕРНОВИК. В ответе «пройдена» (да/нет/неизвестно) и «вердикт» с пояснением, чего не хватает или что лишнее. Работает и с колонтитулами, и с таблицами. Справка: вызовите со строкой «помощь».",
    "имя": "проверка_документа",
    "что_делает": "Проверяет документ: указанные тексты должны быть, запрещённые — отсутствовать",
    "вход": {"файл": "путь к .docx/.xlsx", "найти": "тексты через |", "нет": "запрещённые через |"},
    "выход": {"пройдена": "да/нет/неизвестно", "вердикт": "текст проверки",
              "предупреждение": "замечание по вводу (если есть)"},
    "english": {
        "инструкция": "Checks a Word/Excel document: texts from «найти» must be present, texts from «нет» — absent. Separate texts with «|». Call: файл=C:\\docs\\act.docx; найти=Подпись|Дата; нет=ЧЕРНОВИК. In the answer: «пройдена» (да/нет/неизвестно) and «вердикт» explaining what is missing or extra. Works with headers/footers and tables. Help: call with the string «помощь».",
        "что_делает": "Checks a document: the given texts must be present, forbidden ones absent",
        "вход": {
            "файл": "path to .docx/.xlsx",
            "найти": "texts separated by |",
            "нет": "forbidden texts separated by |"
        },
        "выход": {
            "пройдена": "да/нет/неизвестно (yes/no/unknown)",
            "вердикт": "check text",
            "предупреждение": "note about the input (if any)"
        }
    }
}


def _iter_paras(parent):
    for p in parent.paragraphs:
        yield p
    for t in parent.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in _iter_paras(cell):
                    yield p


def _doc_containers(doc):
    out = [doc]
    for s in doc.sections:
        out += [s.header, s.footer,
                s.first_page_header, s.first_page_footer,
                s.even_page_header, s.even_page_footer]
    return out


def _список(s):
    if isinstance(s, (list, tuple)):
        return [str(x).strip() for x in s if str(x).strip()]
    return [x.strip() for x in re.split(r"\|", str(s or "")) if x.strip()]


def _итог(missing, extra):
    if not missing and not extra:
        return True, "ПРОВЕРКА ПРОЙДЕНА"
    bits = []
    if missing:
        bits.append("не найдено: " + "; ".join(missing))
    if extra:
        bits.append("найдено лишнее: " + "; ".join(extra))
    return False, "ПРОВЕРКА НЕ ПРОЙДЕНА: " + "; ".join(bits)


def _файл_занят(src):
    try:
        with open(src, "rb"):
            return False
    except PermissionError:
        return True


def _check_xlsx(src, find_list, no_list):
    try:
        import openpyxl
    except ImportError:
        return None, "Не установлена библиотека openpyxl. Установи: pip install openpyxl"
    if _файл_занят(src):
        return None, "Файл занят: вероятно, открыт в Excel — закрой его и повтори проверку"
    try:
        wb = openpyxl.load_workbook(src, data_only=True)
    except Exception as e:
        return None, "не удалось открыть Excel-файл: %s" % str(e)[:120]
    части = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and str(c.value).strip():
                    части.append(str(c.value))
    low = "\n".join(части).lower()
    missing = [f for f in find_list if f.lower() not in low]
    extra = [f for f in no_list if f.lower() in low]
    return _итог(missing, extra)


def _выполнить(вход):
    src = tool_common.срезать_кавычки(вход.get("файл") or "")
    if not src:
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: не указан путь к файлу"}
    if os.path.basename(src).startswith("~$"):
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: это временный файл Word/Excel: данных в нём нет, проверь оригинал рядом"}
    if not os.path.isfile(src):
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: Файл не существует: %s" % src}
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".docx", ".xlsx"):
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: работаю только с .docx и .xlsx: старый .doc пересохрани в .docx, xlsx остаётся как есть"}
    find_list = _список(вход.get("найти", ""))
    no_list = _список(вход.get("нет", ""))
    if not find_list and not no_list:
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: не задано ни одного текста для проверки — заполни поле 'найти' и/или 'нет'"}
    if ext == ".xlsx":
        ок, вердикт = _check_xlsx(src, find_list, no_list)
    else:
        try:
            from docx import Document
        except ImportError:
            return {"пройдена": "неизвестно",
                    "вердикт": "ошибка: Не установлена библиотека python-docx. Установи: pip install python-docx"}
        if _файл_занят(src):
            return {"пройдена": "неизвестно",
                    "вердикт": "ошибка: Файл занят: вероятно, открыт в Word — закрой его и повтори проверку"}
        try:
            doc = Document(src)
        except Exception as e:
            return {"пройдена": "неизвестно", "вердикт": "ошибка: %s" % str(e)[:120]}
        части = []
        for c in _doc_containers(doc):
            for p in _iter_paras(c):
                части.append(p.text)
        low = "\n".join(части).lower()
        missing = [f for f in find_list if f.lower() not in low]
        extra = [f for f in no_list if f.lower() in low]
        ок, вердикт = _итог(missing, extra)
    статус = "да" if ок is True else ("нет" if ок is False else "неизвестно")
    return {"пройдена": статус, "вердикт": вердикт}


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
        return {"пройдена": "неизвестно",
                "вердикт": "ошибка: %s: %s" % (type(ошибка).__name__, ошибка)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)