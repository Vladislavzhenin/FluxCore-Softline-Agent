# -*- coding: utf-8 -*-
"""База знаний: добавить статью, найти по запросу, список, удалить, импорт и экспорт файлов.
Импорт поддерживает: .zip, .docx, .doc, .xlsx, .xls, PDF, .xml (+ .txt/.json/.md).
Экспорт сохраняет базу в: .docx, .xlsx, .xml, .zip, PDF, .doc, .xls, .txt, .json.
Хранение — JSON-файл. Если __file__ недоступен, используется папка FluxCore."""
import sys
import io
import json
import os
import re
import textwrap
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape as _escape

import tool_common

# --- Мягкое подключение библиотек (отсутствующие не ломают инструмент) ---
try:
    import docx as _docx
except Exception:
    _docx = None
try:
    import openpyxl as _openpyxl
except Exception:
    _openpyxl = None
try:
    import xlrd as _xlrd
except Exception:
    _xlrd = None
try:
    import xlwt as _xlwt
except Exception:
    _xlwt = None

try:
    import fitz as _fitz  # PyMuPDF
except ImportError:
    _fitz = None

try:
    from pypdf import PdfReader as _PdfReader
except ImportError:
    _PdfReader = None
try:
    from pypdf import PdfReader as _PdfReader
except Exception:
    _PdfReader = None

ОПИСАНИЕ = {
    "инструкция": "Небольшая база знаний. Действия: «добавить» (заголовок, текст), «найти» (запрос), «список», "
                  "«удалить» (номер), «импорт» (файл — путь к файлу), «экспорт» (файл — путь для сохранения). "
                  "Импорт читает файлы форматов: .zip, .docx, .doc, .xlsx, .xls, PDF и .xml (в архиве .zip также "
                  "вложенные файлы этих форматов) и добавляет их содержимое как статьи базы. Экспорт сохраняет "
                  "все статьи в файл форматов: .docx, .xlsx, .xml, .zip, PDF, .doc, .xls, .txt, .json. "
                  "Примеры: действие=добавить; заголовок=Инструкция по возвратам; текст=Возврат оформляется в течение 14 дней / "
                  "действие=найти; запрос=возврат товара / действие=импорт; файл=C:\\данные\\переписки.zip / "
                  "действие=экспорт; файл=C:\\данные\\резерв_базы.docx. Поиск оценивает совпадение слов запроса "
                  "с заголовком и текстом статей. Хранится в json рядом с инструментом. "
                  "Справка: вызовите со строкой «помощь».",
    "имя": "база_знаний",
    "вход": {
        "действие": "что сделать: добавить, найти, список, удалить, импорт или экспорт",
        "заголовок": "заголовок статьи (для добавить)",
        "текст": "текст статьи (для добавить)",
        "запрос": "поисковый запрос (для найти)",
        "номер": "номер статьи (для удалить)",
        "файл": "путь к файлу (для импорт — чтение; для экспорт — сохранение). Форматы: .zip, .docx, .doc, .xlsx, .xls, PDF, .xml"
    },
    "english": {
        "инструкция": "A small knowledge base. Actions: «добавить» (заголовок, текст), «найти» (запрос), «список», "
                      "«удалить» (номер), «импорт» (файл — path to a file), «экспорт» (файл — path to save). "
                      "Import reads files of formats: .zip, .docx, .doc, .xlsx, .xls, PDF and .xml (also nested files "
                      "inside .zip archives) and adds their content as base articles. Export saves all articles to: "
                      ".docx, .xlsx, .xml, .zip, PDF, .doc, .xls, .txt, .json. "
                      "Examples: действие=импорт; файл=C:\\data\\transcripts.zip / действие=экспорт; файл=C:\\data\\backup.docx. "
                      "Search scores the overlap between query words and article titles and texts. "
                      "Stored in json next to the tool. Action names are typed in Russian. Help: call with the string «помощь».",
        "что_делает": "A small knowledge base: adding articles, relevance-scored search, listing, deletion, "
                      "import from .zip/.docx/.doc/.xlsx/.xls/PDF/.xml and export to these formats.",
        "вход": {
            "действие": "what to do: добавить, найти, список, удалить, импорт or экспорт (typed in Russian)",
            "заголовок": "article title (for добавить)",
            "текст": "article text (for добавить)",
            "запрос": "search query (for найти)",
            "номер": "article number (for удалить)",
            "файл": "file path (for импорт — read; for экспорт — save). Formats: .zip, .docx, .doc, .xlsx, .xls, PDF, .xml"
        }
    }
}

try:
    _ПАПКА = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "FluxCore")
except NameError:
    try:
        _ПАПКА = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "FluxCore")
    except Exception:
        _ПАПКА = os.getcwd()

ФАЙЛ = os.path.join(_ПАПКА, "база_знаний_данные.json")

ПОДДЕРЖИВАЕМЫЕ = {".zip", ".docx", ".doc", ".xlsx", ".xls", ".pdf", ".xml", ".txt", ".json", ".md"}
_ЛИМИТ_ФРАГМЕНТА = 3500

_Кандидаты_шрифтов = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\times.ttf",
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]


def _загрузить():
    if os.path.exists(ФАЙЛ):
        try:
            with open(ФАЙЛ, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def _сохранить(статьи):
    каталог = os.path.dirname(ФАЙЛ)
    if каталог and not os.path.exists(каталог):
        os.makedirs(каталог, exist_ok=True)
    with open(ФАЙЛ, "w", encoding="utf-8") as f:
        json.dump(статьи, f, ensure_ascii=False, indent=2)


def _слова(текст):
    result, buf = [], []
    for ch in str(текст or "").lower():
        if ch.isalnum() or ch == "_":
            buf.append(ch)
        else:
            if len(buf) >= 3:
                result.append("".join(buf))
            buf = []
    if len(buf) >= 3:
        result.append("".join(buf))
    return result


def _похожесть(запрос, текст):
    q = _слова(запрос)
    if not q:
        return 0.0
    слова_текста = _слова(текст)
    t = " ".join(слова_текста)
    hits = 0
    for w in q:
        if w in t or any(x.startswith(w[:4]) for x in слова_текста):
            hits += 1
    return round(hits / len(q), 2)


# ===================== ЧТЕНИЕ ФАЙЛОВ =====================

def _текст_из_doc_байты(данные):
    """Грубое извлечение текста из старого бинарного .doc (OLE2) без внешних библиотек."""
    if not данные:
        return None
    лучший = ""
    for кодировка in ("utf-16-le", "cp1251"):
        try:
            s = данные.decode(кодировка, errors="ignore")
        except Exception:
            continue
        фрагменты = re.findall(r"[0-9A-Za-zА-Яа-яЁё \"',.;:!?()%«»\-–—/\r\n]{25,}", s)
        текст = "\n".join(x.strip() for x in фрагменты if x.strip())
        if len(текст) > len(лучший):
            лучший = текст
    return лучший or None


def _текст_из_xls_байты(данные):
    if _xlrd is not None:
        try:
            wb = _xlrd.open_workbook(file_contents=данные)
            части = []
            for лист in wb.sheets():
                части.append("Лист: %s" % лист.name)
                for r in range(лист.nrows):
                    значения = []
                    for c in range(лист.ncols):
                        v = лист.cell_value(r, c)
                        s = str(v).strip()
                        if s:
                            значения.append(s)
                    if значения:
                        части.append(" | ".join(значения))
            return "\n".join(части)
        except Exception:
            pass
    try:
        import pandas as pd
        словарь = pd.read_excel(io.BytesIO(данные), sheet_name=None, header=None)
        части = []
        for имя_листа, df in словарь.items():
            части.append("Лист: %s" % имя_листа)
            for _, строка in df.iterrows():
                значения = [str(v).strip() for v in строка.tolist()
                            if str(v).strip() and str(v).lower() != "nan"]
                if значения:
                    части.append(" | ".join(значения))
        return "\n".join(части)
    except Exception:
        return None


def _текст_из_байтов(данные, ext):
    """Извлекает текст из байтов файла по расширению. Возвращает текст или None."""
    try:
        if ext == ".docx":
            if _docx is None:
                return None
            документ = _docx.Document(io.BytesIO(данные))
            части = [p.text for p in документ.paragraphs if p.text.strip()]
            for таблица in документ.tables:
                for строка in таблица.rows:
                    ячейки = [c.text.strip() for c in строка.cells if c.text.strip()]
                    if ячейки:
                        части.append(" | ".join(ячейки))
            return "\n".join(части)

        if ext == ".doc":
            return _текст_из_doc_байты(данные)

        if ext == ".xlsx":
            if _openpyxl is None:
                return None
            wb = _openpyxl.load_workbook(io.BytesIO(данные), read_only=True, data_only=True)
            части = []
            for ws in wb.worksheets:
                части.append("Лист: %s" % ws.title)
                for строка in ws.iter_rows(values_only=True):
                    значения = [str(v).strip() for v in строка if v is not None and str(v).strip()]
                    if значения:
                        части.append(" | ".join(значения))
            return "\n".join(части)

        if ext == ".xls":
            return _текст_из_xls_байты(данные)

        if ext == ".pdf":
            if _fitz is not None:
                с_файлом = _fitz.open(stream=данные, filetype="pdf")
                try:
                    страницы = [стр.get_text() for стр in с_файлом]
                finally:
                    с_файлом.close()
                текст = "\n".join(t for t in страницы if t and t.strip())
                return текст or None
            if _PdfReader is not None:
                читатель = _PdfReader(io.BytesIO(данные))
                текст = "\n".join((стр.extract_text() or "") for стр in читатель.pages)
                return текст or None
            return None

        if ext == ".xml":
            корень = ET.fromstring(данные)
            части = []
            for el in корень.iter():
                t = (el.text or "").strip()
                if t:
                    части.append(t)
            return "\n".join(части) or None

        if ext == ".txt":
            return данные.decode("utf-8", errors="ignore") or None

        if ext == ".md":
            return данные.decode("utf-8", errors="ignore") or None

        if ext == ".json":
            obj = json.loads(данные.decode("utf-8", errors="ignore"))
            return json.dumps(obj, ensure_ascii=False, indent=1)
    except Exception:
        return None
    return None


def _разобрать_поток(данные, ext, имя, глубина=0):
    """Разбирает поток байтов. Возвращает список пар (имя_источника, текст). Поддерживает вложенные zip."""
    if ext == ".zip":
        if глубина > 1:
            return []
        пары = []
        try:
            with zipfile.ZipFile(io.BytesIO(данные)) as z:
                for член in z.namelist():
                    if член.endswith("/"):
                        continue
                    e = os.path.splitext(член)[1].lower()
                    if e not in ПОДДЕРЖИВАЕМЫЕ:
                        continue
                    try:
                        содержимое = z.read(член)
                    except Exception:
                        continue
                    пары.extend(_разобрать_поток(содержимое, e, член, глубина + 1))
        except Exception:
            pass
        return пары
    текст = _текст_из_байтов(данные, ext)
    if текст and текст.strip():
        return [(имя, текст)]
    return []


def _нарезать(текст, лимит=_ЛИМИТ_ФРАГМЕНТА):
    """Делит длинный текст на фрагменты не длиннее лимита (по абзацам)."""
    абзацы = [p.strip() for p in re.split(r"\n\s*\n", текст) if p.strip()]
    фрагменты, текущий = [], ""
    for аб in абзацы:
        if len(аб) > лимит:
            if текущий:
                фрагменты.append(текущий)
                текущий = ""
            for i in range(0, len(аб), лимит):
                фрагменты.append(аб[i:i + лимит])
            continue
        if len(текущий) + len(аб) + 2 > лимит:
            фрагменты.append(текущий)
            текущий = аб
        else:
            текущий = (текущий + "\n\n" + аб).strip()
    if текущий:
        фрагменты.append(текущий)
    return фрагменты or [текст[:лимит]]


def _добавить_статьи_из_текстов(пары, статьи):
    добавлено = 0
    for имя_источника, текст in пары:
        база = os.path.splitext(os.path.basename(имя_источника))[0] or "файл"
        фрагменты = _нарезать(текст)
        for i, фрагмент in enumerate(фрагменты, 1):
            заголовок = база if len(фрагменты) == 1 else "%s — часть %d" % (база, i)
            номер = max([s.get("номер", 0) for s in статьи], default=0) + 1
            статьи.append({"номер": номер, "заголовок": заголовок, "текст": фрагмент})
            добавлено += 1
    return добавлено


# ===================== ЗАПИСЬ ФАЙЛОВ =====================

def _статьи_в_текст(статьи):
    части = []
    for s in статьи:
        части.append("=== %d. %s ===" % (s.get("номер", 0), s.get("заголовок", "")))
        части.append(str(s.get("текст", "")))
        части.append("")
    return "\n".join(части)


def _найти_шрифт():
    for путь in _Кандидаты_шрифтов:
        if os.path.exists(путь):
            return путь
    try:
        for имя_ф in os.listdir(_ПАПКА):
            if имя_ф.lower().endswith(".ttf"):
                return os.path.join(_ПАПКА, имя_ф)
    except Exception:
        pass
    return None


def _экспорт_pdf(файл, статьи):
    текст = _статьи_в_текст(статьи)
    шрифт = _найти_шрифт()
    if _fitz is not None:
        if not шрифт:
            raise ValueError("Не найден шрифт с кириллицей (arial.ttf / DejaVuSans.ttf) для экспорта в PDF.")
        doc = _fitz.open()
        try:
            for блок in _нарезать(текст, 3000):
                страница = doc.new_page()
                rect = _fitz.Rect(50, 50, страница.rect.width - 50, страница.rect.height - 50)
                страница.insert_textbox(rect, блок, fontname="kb", fontfile=шрифт, fontsize=10)
            doc.save(файл)
        finally:
            doc.close()
        return
    if not шрифт:
        raise ValueError("Не найден шрифт с кириллицей для экспорта в PDF, а PyMuPDF не установлен.")
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    pdfmetrics.registerFont(TTFont("KB", шрифт))
    c = canvas.Canvas(файл)
    y = 800
    for строка in текст.split("\n"):
        for кусок in textwrap.wrap(строка, 95) or [""]:
            c.setFont("KB", 10)
            c.drawString(40, y, кусок)
            y -= 14
            if y < 40:
                c.showPage()
                y = 800
    c.save()


def _экспорт_в_файл(файл, статьи):
    ext = os.path.splitext(файл)[1].lower()
    текст = _статьи_в_текст(статьи)

    if ext == ".docx":
        if _docx is None:
            raise ValueError("Библиотека python-docx не установлена — экспорт в .docx недоступен.")
        документ = _docx.Document()
        for s in статьи:
            документ.add_heading(str(s.get("заголовок", "Без заголовка")), level=1)
            for абзац in str(s.get("текст", "")).split("\n"):
                документ.add_paragraph(абзац)
        документ.save(файл)
        return

    if ext == ".xlsx":
        if _openpyxl is None:
            raise ValueError("Библиотека openpyxl не установлена — экспорт в .xlsx недоступен.")
        wb = _openpyxl.Workbook()
        ws = wb.active
        ws.title = "База знаний"
        ws.append(["номер", "заголовок", "текст"])
        for s in статьи:
            ws.append([s.get("номер"), s.get("заголовок"), s.get("текст")])
        wb.save(файл)
        return

    if ext == ".xml":
        корень = ET.Element("база_знаний")
        for s in статьи:
            статья = ET.SubElement(корень, "статья")
            ET.SubElement(статья, "номер").text = str(s.get("номер", ""))
            ET.SubElement(статья, "заголовок").text = str(s.get("заголовок", ""))
            ET.SubElement(статья, "текст").text = str(s.get("текст", ""))
        ET.ElementTree(корень).write(файл, encoding="utf-8", xml_declaration=True)
        return

    if ext == ".pdf":
        _экспорт_pdf(файл, статьи)
        return

    if ext == ".zip":
        корень = ET.Element("база_знаний")
        for s in статьи:
            статья = ET.SubElement(корень, "статья")
            ET.SubElement(статья, "номер").text = str(s.get("номер", ""))
            ET.SubElement(статья, "заголовок").text = str(s.get("заголовок", ""))
            ET.SubElement(статья, "текст").text = str(s.get("текст", ""))
        xml_байты = ET.tostring(корень, encoding="utf-8", xml_declaration=True)
        with zipfile.ZipFile(файл, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("база_знаний.xml", xml_байты)
            z.writestr("база_знаний.txt", текст.encode("utf-8"))
        return

    if ext == ".doc":
        # Word открывает HTML-документ с расширением .doc напрямую (совместимый формат).
        html = ["<html><head><meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\">"
                "<title>База знаний</title></head><body>"]
        for s in статьи:
            html.append("<h1>%s</h1>" % _escape(str(s.get("заголовок", ""))))
            html.append("<p>%s</p>" % _escape(str(s.get("текст", ""))).replace("\n", "<br>"))
        html.append("</body></html>")
        with open(файл, "w", encoding="utf-8") as f:
            f.write("\n".join(html))
        return

    if ext == ".xls":
        if _xlwt is not None:
            wb = _xlwt.Workbook()
            ws = wb.add_sheet("База знаний")
            ws.write(0, 0, "номер")
            ws.write(0, 1, "заголовок")
            ws.write(0, 2, "текст")
            for r, s in enumerate(статьи, 1):
                ws.write(r, 0, s.get("номер", ""))
                ws.write(r, 1, str(s.get("заголовок", "")))
                ws.write(r, 2, str(s.get("текст", "")))
            wb.save(файл)
        else:
            # Резерв: Excel открывает HTML-таблицу с расширением .xls (возможен запрос подтверждения).
            html = ["<html><head><meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\">"
                    "</head><body><table border=\"1\"><tr><th>номер</th><th>заголовок</th><th>текст</th></tr>"]
            for s in статьи:
                html.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                    _escape(str(s.get("номер", ""))), _escape(str(s.get("заголовок", ""))),
                    _escape(str(s.get("текст", "")))))
            html.append("</table></body></html>")
            with open(файл, "w", encoding="utf-8") as f:
                f.write("\n".join(html))
        return

    if ext in (".txt", ".md", ".json"):
        with open(файл, "w", encoding="utf-8") as f:
            if ext == ".json":
                json.dump(статьи, f, ensure_ascii=False, indent=2)
            else:
                f.write(текст)
        return

    raise ValueError("Неизвестный формат экспорта: %s. Допустимо: .docx, .xlsx, .xml, .zip, .pdf, .doc, .xls, .txt, .json" % ext)


_КАРТА = {"добавить": ["заголовок", "текст"], "найти": ["запрос"], "удалить": ["номер"],
          "импорт": ["файл"], "экспорт": ["файл"]}


def _РАЗБОР_СТРОКИ(строка):
    return tool_common.разобрать_строку(
        строка, tool_common.поля_описания(ОПИСАНИЕ), _КАРТА)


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


def _ОБРАБОТКА(данные=None):
    данные = данные or {}
    действие = str(данные.get("действие") or "").strip().lower()
    if not действие:
        действие = "список"

    if действие == "добавить":
        заголовок = str(данные.get("заголовок") or "").strip()
        текст = str(данные.get("текст") or "").strip()
        if not заголовок:
            return {"статус": "ошибка", "сообщение": "Не указан заголовок статьи."}
        статьи = _загрузить()
        номер = max([s.get("номер", 0) for s in статьи], default=0) + 1
        статьи.append({"номер": номер, "заголовок": заголовок, "текст": текст})
        try:
            _сохранить(статьи)
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось сохранить: %s" % e}
        return {"статус": "ok", "сообщение": "Статья добавлена.", "номер": номер}

    if действие == "найти":
        запрос = str(данные.get("запрос") or "").strip()
        статьи = _загрузить()
        результаты = []
        for s in статьи:
            очки = max(_похожесть(запрос, s.get("заголовок", "")),
                       _похожесть(запрос, s.get("текст", "")))
            if очки > 0:
                результаты.append({"номер": s.get("номер"), "заголовок": s.get("заголовок"),
                                   "релевантность": очки})
        результаты.sort(key=lambda x: -x["релевантность"])
        return {"статус": "ok", "найдено": len(результаты), "результаты": результаты[:5]}

    if действие == "список":
        статьи = _загрузить()
        return {"статус": "ok", "количество": len(статьи),
                "статьи": [{"номер": s.get("номер"), "заголовок": s.get("заголовок")} for s in статьи]}

    if действие == "удалить":
        try:
            номер = int(данные.get("номер"))
        except (TypeError, ValueError):
            return {"статус": "ошибка", "сообщение": "Не указан номер статьи."}
        статьи = _загрузить()
        новые = [s for s in статьи if s.get("номер") != номер]
        if len(новые) == len(статьи):
            return {"статус": "ошибка", "сообщение": "Статья с таким номером не найдена."}
        try:
            _сохранить(новые)
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось сохранить: %s" % e}
        return {"статус": "ok", "сообщение": "Статья удалена."}

    if действие == "импорт":
        файл = str(данные.get("файл") or "").strip().strip('"').strip("'")
        if not файл:
            return {"статус": "ошибка", "сообщение": "Не указан путь к файлу (поле «файл»)."}
        if not os.path.isfile(файл):
            return {"статус": "ошибка", "сообщение": "Файл не найден: %s" % файл}
        ext = os.path.splitext(файл)[1].lower()
        if ext not in ПОДДЕРЖИВАЕМЫЕ:
            return {"статус": "ошибка",
                    "сообщение": "Формат %s не поддерживается. Поддерживаются: .zip, .docx, .doc, .xlsx, .xls, .pdf, .xml" % ext}
        try:
            with open(файл, "rb") as f:
                содержимое = f.read()
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось открыть файл: %s" % e}
        пары = _разобрать_поток(содержимое, ext, os.path.basename(файл))
        if not пары:
            недоступно = []
            if ext == ".docx" and _docx is None:
                недоступно.append("python-docx")
            if ext == ".xlsx" and _openpyxl is None:
                недоступно.append("openpyxl")
            if ext == ".pdf" and _fitz is None and _PdfReader is None:
                недоступно.append("PyMuPDF или pypdf")
            if недоступно:
                return {"статус": "ошибка",
                        "сообщение": "Не установлены библиотеки: %s. Установите их и повторите импорт." % ", ".join(недоступно)}
            return {"статус": "ошибка",
                    "сообщение": "Не удалось извлечь текст из файла. Проверьте, что файл не пуст и не повреждён."}
        статьи = _загрузить()
        добавлено = _добавить_статьи_из_текстов(пары, статьи)
        try:
            _сохранить(статьи)
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось сохранить базу: %s" % e}
        return {"статус": "ok", "сообщение": "Импортировано статей: %d." % добавлено,
                "добавлено": добавлено, "источник": os.path.basename(файл)}

    if действие == "экспорт":
        файл = str(данные.get("файл") or "").strip().strip('"').strip("'")
        if not файл:
            return {"статус": "ошибка", "сообщение": "Не указан путь для сохранения (поле «файл»)."}
        статьи = _загрузить()
        if not статьи:
            return {"статус": "ошибка", "сообщение": "База знаний пуста — экспортировать нечего."}
        try:
            _экспорт_в_файл(файл, статьи)
        except ValueError as e:
            return {"статус": "ошибка", "сообщение": str(e)}
        except Exception as e:
            return {"статус": "ошибка", "сообщение": "Не удалось сохранить файл: %s" % e}
        return {"статус": "ok", "сообщение": "Экспортировано статей: %d в файл %s." % (len(статьи), файл),
                "статей": len(статьи)}

    return {"статус": "ошибка", "сообщение": "Неизвестное действие.",
            "допустимо": "добавить, найти, список, удалить, импорт, экспорт"}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)