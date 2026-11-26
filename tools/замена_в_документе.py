# -*- coding: utf-8 -*-
import os, shutil

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Создаёт НОВУЮ копию Word/Excel-документа с заменами и вставками — оригинал не трогает. Поля: «файл» (путь), «правила» (пары старый=новый через «;», пустая замена = удалить), «вставки» («после:Якорь:текст» или «до:Якорь:текст» через «|», только Word), «папка_вывода» (пусто — подпапка «изменено»). Пример: файл=C:\\документы\\акт.docx; правила=2023=2024;ВНИМАНИЕ= / вставки=после:Итого:Итоговая сумма. Результат — готовый файл в «папка_вывода». Справка: вызовите со строкой «помощь».",
    "имя": "замена_в_документе",
    "что_делает": "Создаёт НОВУЮ копию документа (Word или Excel) с заменами и вставками; оригинал не трогает",
    "вход": {"файл": "путь к .docx/.xlsx",
             "правила": "пары старый=новый через ; ; пустая замена = удалить",
             "вставки": "после:Якорь:текст или до:Якорь:текст через | (только Word)",
             "папка_вывода": "куда сохранить; пусто — подпапка «изменено»"},
    "выход": {"файл": "путь результата", "замен": "сколько замен",
              "вставок": "сколько вставок",
              "не_найдены_якоря": "якоря, которых нет в документе",
              "ошибка": "текст, только если что-то не так"},
    "english": {
        "инструкция": "Creates a NEW copy of a Word/Excel document with replacements and insertions — the original is not touched. Fields: «файл» (path), «правила» (old=new pairs separated by «;», empty replacement = delete), «вставки» («после:Anchor:text» or «до:Anchor:text» separated by «|», Word only), «папка_вывода» (empty — subfolder «изменено»). Example: файл=C:\\docs\\act.docx; правила=2023=2024;ВНИМАНИЕ= / вставки=после:Итого:Final amount. The «после:»/«до:» keywords are typed in Russian — otherwise the tool will not recognise them. Result: a ready file in «папка_вывода». Help: call with the string «помощь».",
        "что_делает": "Creates a NEW copy of a document (Word or Excel) with replacements and insertions; the original is not touched",
        "вход": {
            "файл": "path to .docx/.xlsx",
            "правила": "old=new pairs separated by ; ; empty replacement = delete",
            "вставки": "после:Anchor:text or до:Anchor:text separated by | (Word only; keywords typed in Russian)",
            "папка_вывода": "where to save; empty — subfolder «изменено»"
        },
        "выход": {
            "файл": "path of the result",
            "замен": "number of replacements",
            "вставок": "number of insertions",
            "не_найдены_якоря": "anchors missing from the document",
            "ошибка": "text, only if something went wrong"
        }
    }
}


def _убрать(путь):
    try:
        if os.path.exists(путь):
            os.remove(путь)
    except OSError:
        pass


def _replace_in_runs(para, old, new):
    texts = [r.text for r in para.runs]
    full = "".join(texts)
    if old not in full:
        return 0
    count = full.count(old)
    merged = full.replace(old, new)
    pos, bounds = 0, []
    for t in texts:
        bounds.append(pos + len(t))
        pos += len(t)
    total = len(full)
    if total == 0:
        return count
    new_total, cursor = len(merged), 0
    for i, r in enumerate(para.runs):
        if i == len(para.runs) - 1:
            r.text = merged[cursor:]
        else:
            take = max(0, round(bounds[i] / total * new_total) - cursor)
            r.text = merged[cursor:cursor + take]
            cursor += take
    return count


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


def apply_replaces(doc, rules):
    total = 0
    for c in _doc_containers(doc):
        for p in _iter_paras(c):
            for old, new in rules:
                total += _replace_in_runs(p, old, new)
    return total


def _insert_para(p, where, text):
    from docx.oxml import OxmlElement
    from docx.text.paragraph import Paragraph
    new = OxmlElement("w:p")
    (p._p.addnext if where == "после" else p._p.addprevious)(new)
    np = Paragraph(new, p._parent)
    try:
        np.style = p.style
    except Exception:
        pass
    np.add_run(text)


def _find_hits(paras, anchor):
    hits = [p for p in paras if p.text.strip() == anchor]
    if not hits:
        low = anchor.lower()
        hits = [p for p in paras if low in p.text.lower()]
    return hits


def collect_insert_plan(doc, inserts):
    paras = []
    for c in _doc_containers(doc):
        paras.extend(_iter_paras(c))
    план = []
    for where, anchor, text in inserts:
        for p in _find_hits(paras, anchor):
            план.append((p, where, text))
    return план


def _правила(строка):
    правила = []
    for кусок in (строка or "").split(";"):
        кусок = кусок.strip()
        if not кусок:
            continue
        if "=" not in кусок:
            raise ValueError("В правиле нет «=»: %s" % кусок)
        старый, новый = кусок.split("=", 1)
        старый = старый.strip()
        if not старый:
            raise ValueError(
                "Пустая старая часть в правиле «%s» запрещена: так текст вставился бы "
                "между каждым символом. Для удаления напиши «старый=», "
                "для вставки — используй поле «вставки»." % кусок)
        правила.append((старый, новый.strip()))
    return правила


def _вставки(строка):
    вставки = []
    for кусок in (строка or "").split("|"):
        кусок = кусок.strip()
        if not кусок:
            continue
        части = кусок.split(":", 2)
        if len(части) != 3 or части[0].strip() not in ("после", "до"):
            raise ValueError("Вставка должна быть вида «после:Якорь:текст»: %s" % кусок)
        вставки.append((части[0].strip(), части[1].strip(), части[2]))
    return вставки


def _обработать_xlsx(src, dst, правила):
    try:
        import openpyxl
    except ImportError:
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не установлена библиотека openpyxl. Установи: pip install openpyxl"}
    try:
        wb = openpyxl.load_workbook(src)
    except Exception:
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось прочитать файл (повреждён или это не .xlsx)"}
    tmp = dst + ".tmp"
    n_rep = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                v = cell.value
                if not isinstance(v, str) or v.startswith("="):
                    continue
                newv = v
                for old, new in правила:
                    if old in newv:
                        n_rep += newv.count(old)
                        newv = newv.replace(old, new)
                if newv != v:
                    cell.value = newv
    try:
        wb.save(tmp)
        os.replace(tmp, dst)
    except Exception as ошибка:
        _убрать(tmp)
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось сохранить: %s" % ошибка}
    return {"файл": dst, "замен": n_rep, "вставок": 0}


def _обработать_docx(src, dst, правила, вставки):
    try:
        from docx import Document
    except ImportError:
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не установлена библиотека python-docx. Установи: pip install python-docx"}
    tmp = dst + ".tmp"
    try:
        shutil.copy2(src, tmp)
    except OSError as ошибка:
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось скопировать файл: %s" % ошибка}
    try:
        doc = Document(tmp)
    except Exception:
        _убрать(tmp)
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось прочитать файл (повреждён или это не .docx)"}
    план = collect_insert_plan(doc, вставки)
    найдено_якорей = {a for _, a, _ in план}
    замен = apply_replaces(doc, правила)
    вставлено = 0
    for p, where, text in план:
        try:
            _insert_para(p, where, text)
            вставлено += 1
        except Exception:
            pass
    try:
        doc.save(tmp)
        os.replace(tmp, dst)
    except Exception as ошибка:
        _убрать(tmp)
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось сохранить: %s" % ошибка}
    не_найдены = []
    for a in dict.fromkeys(a for _, a, _ in вставки):
        if a not in найдено_якорей:
            не_найдены.append(a)
    return {"файл": dst, "замен": замен, "вставок": вставлено,
            "не_найдены_якоря": не_найдены}


def _выполнить(вход):
    src = str(вход.get("файл") or "").strip().strip('"')
    if not src:
        return {"файл": "", "замен": 0, "вставок": 0, "ошибка": "Не указан файл"}
    if not os.path.isfile(src):
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Файл не существует: %s" % src}
    try:
        правила = _правила(вход.get("правила", ""))
        вставки = _вставки(вход.get("вставки", ""))
    except ValueError as ошибка:
        return {"файл": src, "замен": 0, "вставок": 0, "ошибка": str(ошибка)}
    нижнее = src.lower()
    if нижнее.endswith(".doc"):
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Старый формат .doc не читается. Открой файл в Word и пересохрани как .docx"}
    if not нижнее.endswith((".docx", ".xlsx")):
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Поддерживаются файлы .docx и .xlsx: %s" % os.path.basename(src)}
    out_dir = вход.get("папка_вывода") or os.path.join(
        os.path.dirname(os.path.abspath(src)), "изменено")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as ошибка:
        return {"файл": src, "замен": 0, "вставок": 0,
                "ошибка": "Не удалось создать папку вывода: %s" % ошибка}
    name = os.path.basename(src)
    dst = os.path.join(out_dir, name)
    if os.path.abspath(dst) == os.path.abspath(src):
        stem, ext = os.path.splitext(name)
        dst = os.path.join(out_dir, stem + "_новый" + ext)
    if нижнее.endswith(".xlsx"):
        return _обработать_xlsx(src, dst, правила)
    return _обработать_docx(src, dst, правила, вставки)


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
    return _выполнить(данные)


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)