# -*- coding: utf-8 -*-
# Инструмент FluxCore: извлечение полей договора из текста документа.
import os
import re

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Выуживает из документа ключевые поля: номер договора, даты, суммы в рублях, ИНН (с проверкой контрольной суммы), email и телефоны. Поле «текст» — сам текст ИЛИ путь к файлу (.docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json). Пример: текст=C:\\договоры\\№112-2024.docx. В ответе: «номер_договора», «даты», «суммы», «ИНН», «email», «телефоны». Справка: вызовите со строкой «помощь».",
    "имя": "извлечение_данных",
    "что_делает": ("Извлекает из документа ключевые поля: номер договора, даты, суммы в рублях, "
                   "ИНН, email и телефоны. Принимает текст напрямую или путь к файлу: "
                   ".docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json"),
    "вход": {
        "текст": "текст документа или путь к файлу (.docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json)",
    },
    "выход": {
        "номер_договора": "номер договора или null",
        "даты": "список дат",
        "суммы": "список сумм числами",
        "ИНН": "список ИНН (проверяются по контрольной сумме)",
        "email": "список email",
        "телефоны": "список телефонов",
        "предупреждение": "появляется, если файл есть, но ничего не найдено",
        "ошибка": "текст, только если что-то не так",
    },
    "english": {
        "инструкция": "Pulls key fields out of a document: contract number, dates, ruble amounts, TIN (with checksum validation), emails and phone numbers. Field «текст» is the text itself OR a path to a file (.docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json). Example: текст=C:\\contracts\\№112-2024.docx. In the answer: «номер_договора», «даты», «суммы», «ИНН», «email», «телефоны». Help: call with the string «помощь».",
        "что_делает": "Extracts key fields from a document: contract number, dates, ruble amounts, TIN, emails and phone numbers. Accepts the text directly or a file path: .docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json",
        "вход": {
            "текст": "document text or a path to a file (.docx, .rtf, .xlsx, .txt, .csv, .md, .log, .json)"
        },
        "выход": {
            "номер_договора": "contract number or null",
            "даты": "list of dates",
            "суммы": "list of amounts as numbers",
            "ИНН": "list of TINs (checksum-validated)",
            "email": "list of emails",
            "телефоны": "list of phone numbers",
            "предупреждение": "appears if the file is there but nothing was found",
            "ошибка": "text, only if something went wrong"
        }
    }
}

RE_NUM = re.compile(r"№\s*([0-9]+(?:[-/][0-9A-Za-zА-Яа-яЁё]+)*)")
RE_NUM2 = re.compile(r"договор[^0-9№]*?(?:№\s*)?([0-9]+(?:[-/][0-9A-Za-zА-Яа-яЁё]+)*)", re.IGNORECASE)
RE_DATE1 = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")
RE_DATE2 = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
RE_DATE3 = re.compile(r"\b(\d{4}-\d{2}-\d{2})T\d{2}:\d{2}")
RE_SUM = re.compile(r"(\d[\d\s\u00a0]*)(?:[.,](\d{1,2}))?\s*(?:руб|₽|р\.)", re.IGNORECASE)
RE_INN = re.compile(r"\b(\d{10}|\d{12})\b")
RE_MAIL = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
RE_PHONE = re.compile(r"(?:\+7|8)[\s(]*\d{3}[\s)]*[\d\s-]{7,12}")

ИЗВЕСТНЫЕ_РАСШИРЕНИЯ = (".docx", ".rtf", ".xlsx", ".txt", ".csv", ".md", ".log", ".json",
                        ".yaml", ".yml", ".ini", ".xml")


def _инн_ок(s):
    цифры = [int(c) for c in s]
    if len(цифры) == 10:
        коэф = [2, 4, 10, 3, 5, 9, 4, 6, 8]
        контроль = sum(a * b for a, b in zip(цифры[:9], коэф)) % 11 % 10
        return контроль == цифры[9]
    if len(цифры) == 12:
        к1 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
        к2 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
        к1с = sum(a * b for a, b in zip(цифры[:10], к1)) % 11 % 10
        к2с = sum(a * b for a, b in zip(цифры[:11], к2)) % 11 % 10
        return к1с == цифры[10] and к2с == цифры[11]
    return False


def _читать_текст(путь):
    с_байтов = open(путь, "rb").read()
    for кодир in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return с_байтов.decode(кодир)
        except (UnicodeDecodeError, ValueError):
            continue
    return с_байтов.decode("latin-1", errors="replace")


def _из_rtf(путь):
    с_байтов = open(путь, "rb").read()
    текст = с_байтов.decode("latin-1")

    def _hex(m):
        try:
            return bytes([int(m.group(1), 16)]).decode("cp1251")
        except Exception:
            return " "

    def _юник(m):
        try:
            n = int(m.group(1))
            if n > 32767:
                n -= 65536
            return chr(n)
        except Exception:
            return " "

    текст = re.sub(r"\\'([0-9a-fA-F]{2})", _hex, текст)
    текст = re.sub(r"\\u(-?\d{1,6})\??", _юник, текст)
    for слово in ("fonttbl", "colortbl", "stylesheet", "info", "pict", "objdata"):
        текст = re.sub(r"\{\s*\\\\" + слово + r"[^{}]*\}", " ", текст, flags=re.DOTALL)
    текст = re.sub(r"\\[a-zA-Z]+-?\d* ?", " ", текст)
    текст = текст.replace("{", " ").replace("}", " ")
    return текст


def _docx_по_zip(путь):
    import zipfile
    with zipfile.ZipFile(путь) as архив:
        имена = [n for n in архив.namelist()
                 if re.match(r"word/(document|header\d*|footer\d*)\.xml$", n)]
        части = []
        for имя in sorted(имена, key=lambda n: (n != "word/document.xml", n)):
            xml = архив.read(имя).decode("utf-8", "replace")
            xml = xml.replace("</w:p>", "\n")
            xml = re.sub(r"<[^>]+>", "", xml)
            части.append(xml)
    return "\n".join(части)


def _из_docx(путь):
    try:
        from docx import Document
    except ImportError:
        return None
    doc = Document(путь)
    части = []

    def обойти(родитель):
        for p in родитель.paragraphs:
            части.append(p.text)
        for t in родитель.tables:
            for ряд in t.rows:
                for ячейка in ряд.cells:
                    обойти(ячейка)

    обойти(doc)
    for секция in doc.sections:
        for контейнер in (секция.header, секция.footer,
                          секция.first_page_header, секция.first_page_footer):
            try:
                for p in контейнер.paragraphs:
                    части.append(p.text)
            except Exception:
                pass
    текст = "\n".join(x for x in части if x and x.strip())
    return текст or None


def _из_xlsx(путь):
    import openpyxl
    книга = openpyxl.load_workbook(путь, data_only=True, read_only=True)
    части = []
    for лист in книга.worksheets:
        for ряд in лист.iter_rows(values_only=True):
            for знач in ряд:
                if знач is not None:
                    части.append(str(знач))
    книга.close()
    return "\n".join(части)


def _прочитать_файл(путь):
    нижнее = путь.lower()
    if нижнее.endswith(".docx"):
        текст = None
        try:
            текст = _из_docx(путь)
        except ImportError:
            текст = None
        except Exception:
            текст = None
        if текст is None:
            try:
                текст = _docx_по_zip(путь)
            except Exception:
                текст = None
        if текст is None:
            raise ValueError("Не удалось прочитать файл: повреждён или это не .docx")
        return текст
    if нижнее.endswith(".rtf"):
        return _из_rtf(путь)
    if нижнее.endswith((".xlsx", ".xlsm")):
        try:
            return _из_xlsx(путь)
        except ImportError:
            raise ValueError("Не установлена библиотека openpyxl для Excel-файлов. "
                             "Установи: pip install openpyxl (или пересохрани как .csv)")
    return _читать_текст(путь)


def _to_float(int_part, frac_part):
    цифры = int_part.replace(" ", "").replace("\u00a0", "")
    value = float(цифры)
    if frac_part:
        value += int(frac_part) / (10.0 ** len(frac_part))
    return value


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ))


def run(*args, **kwargs):
    данные = {}
    for _a in args:
        if isinstance(_a, dict):
            данные.update(_a)
        elif isinstance(_a, str) and _a.strip():
            _a = _a.strip()
            if "||" in _a or "=" in _a.split(";")[0]:
                данные.update(_РАЗБОР_СТРОКИ(_a))
            else:
                данные.update({"текст": _a})
    if kwargs:
        данные.update(kwargs)
    return _ОБРАБОТКА(данные)


def _ОБРАБОТКА(vhod=None, **kw):
    try:
        if not vhod and kw:
            vhod = dict(kw)
        текст = ""
        if isinstance(vhod, dict):
            текст = str(vhod.get("текст") or vhod.get("файл") or vhod.get("путь") or "")
        elif isinstance(vhod, str):
            текст = vhod
        текст = текст.strip()
        for пары in (('"', '"'), ('«', '»'), ('“', '”'), ("'", "'")):
            if len(текст) >= 2 and текст.startswith(пары[0]) and текст.endswith(пары[1]):
                текст = текст[1:-1].strip()
        if not текст:
            return {"ошибка": "Не задан текст документа. Укажите параметр 'текст'."}
        нижнее_имя = os.path.basename(текст.replace("\\", "/").split("/")[-1].strip())
        расширение = os.path.splitext(нижнее_имя)[1].lower()
        if расширение == ".doc":
            return {"ошибка": "Старый формат .doc не читается. Открой файл в Word и пересохрани как .docx."}
        if расширение == ".pdf":
            return {"ошибка": "PDF не читается. Пересохрани текст в .txt или .docx."}
        if os.path.isfile(текст):
            текст = _прочитать_файл(текст)
        elif расширение in ИЗВЕСТНЫЕ_РАСШИРЕНИЯ:
            return {"ошибка": "Файл не существует: %s" % текст}
        result = {"номер_договора": None, "даты": [], "суммы": [], "ИНН": [], "email": [], "телефоны": []}
        m = RE_NUM.search(текст)
        if not m:
            m2 = RE_NUM2.search(текст)
            if m2:
                result["номер_договора"] = m2.group(1)
        else:
            result["номер_договора"] = m.group(1)
        for pat in (RE_DATE1, RE_DATE2, RE_DATE3):
            for d in pat.findall(текст):
                if isinstance(d, tuple):
                    d = d[0]
                if d not in result["даты"]:
                    result["даты"].append(d)
        for s in RE_SUM.finditer(текст):
            value = _to_float(s.group(1), s.group(2))
            if value not in result["суммы"]:
                result["суммы"].append(value)
        for i in RE_INN.findall(текст):
            if i not in result["ИНН"]:
                result["ИНН"].append(i)
        верные = [i for i in result["ИНН"] if _инн_ок(i)]
        if верные:
            result["ИНН"] = верные
        for e in RE_MAIL.findall(текст):
            e = e.rstrip(".")
            if e not in result["email"]:
                result["email"].append(e)
        for p in RE_PHONE.findall(текст):
            clean = re.sub(r"[^+0-9]", "", p)
            if clean and len(clean) >= 10 and clean not in result["телефоны"]:
                result["телефоны"].append(clean)
        если_пусто = (result["номер_договора"] is None and not result["даты"]
                      and not result["суммы"] and not result["ИНН"]
                      and not result["email"] and not result["телефоны"])
        if если_пусто:
            result["предупреждение"] = ("Ничего не найдено. Если это путь к файлу — проверь формат "
                                        "(.doc и .pdf не читаются: пересохрани в .docx или .txt); "
                                        "если это текст — проверь, тот ли это документ.")
        return result
    except Exception as exc:
        return {"ошибка": "Не удалось извлечь данные: " + str(exc)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)