# -*- coding: utf-8 -*-
"""
анализ_данных — инструмент FluxCore для трека «Аналитик данных».

Читает таблицу (CSV или Excel), считает статистику по колонкам,
находит аномалии и отвечает на вопрос обычным языком.

Всё на стандартной библиотеке Python: регистрируется на любой машине,
openpyxl нужен только для .xlsx и подсказывается при запуске.
"""

import csv
import math
import os
import re
import statistics

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Читает CSV или Excel и отвечает на вопросы по данным. Поле «вопрос»: «среднее/сумма/мин/макс по колонка», «сколько строк», «сколько строк где колонка=значение», «уникальные колонка»; пусто — общая сводка с аномалиями. Примеры: файл=C:\\данные\\продажи.csv; вопрос=среднее по выручка / файл=...; вопрос=сколько строк где регион=Москва. Числа понимает в видах «120 000» и «120000,50». Справка: вызовите со строкой «помощь».",
    "имя": "анализ_данных",
    "что_делает": "Читает CSV или Excel: сводка по колонкам, аномалии и ответ на вопрос обычным языком",
    "вход": {
        "файл": "путь к CSV или Excel",
        "вопрос": "среднее/сумма/мин/макс по колонке, «сколько строк», «сколько строк где колонка=значение», «уникальные колонка»; пусто — сводка",
    },
    "выход": {
        "ответ": "текст ответа",
        "строк": "число строк с данными",
        "колонки": "список имён колонок",
        "сводка": "статистика по числовым колонкам",
        "аномалии": "выбросы по правилу IQR",
        "ошибка": "текст, только если что-то не так",
    },
    "english": {
        "инструкция": "Reads CSV or Excel and answers questions about the data. Field «вопрос»: «среднее/сумма/мин/макс по колонка», «сколько строк», «сколько строк где колонка=значение», «уникальные колонка»; empty — a general summary with anomalies. Examples: файл=C:\\data\\sales.csv; вопрос=среднее по выручка / файл=...; вопрос=сколько строк где регион=Москва. Understands numbers written as «120 000» and «120000,50». The question keywords are typed in Russian. Help: call with the string «помощь».",
        "что_делает": "Reads CSV or Excel: column summary, anomalies and a plain-language answer to a question",
        "вход": {
            "файл": "path to CSV or Excel",
            "вопрос": "среднее/сумма/мин/макс по column, «сколько строк», «сколько строк где column=value», «уникальные column»; empty — summary (typed in Russian)"
        },
        "выход": {
            "ответ": "answer text",
            "строк": "number of data rows",
            "колонки": "list of column names",
            "сводка": "statistics for numeric columns",
            "аномалии": "outliers by the IQR rule",
            "ошибка": "text, only if something went wrong"
        }
    }
}


def _прочитать(путь):
    нижнее = путь.lower()
    if нижнее.endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise ValueError(
                "Не установлена библиотека openpyxl для Excel-файлов. "
                "Установи: pip install openpyxl (или пришли CSV — он работает без библиотек)")
        книга = openpyxl.load_workbook(путь, data_only=True)
        лист = книга.worksheets[0]
        ряды = [list(r) for r in лист.iter_rows(values_only=True)]
    elif нижнее.endswith((".csv", ".txt")):
        с_байтов = open(путь, "rb").read()
        текст = None
        for кодир in ("utf-8-sig", "cp1251", "latin-1"):
            try:
                текст = с_байтов.decode(кодир)
                break
            except (UnicodeDecodeError, ValueError):
                continue
        if текст is None:
            raise ValueError("Не удалось определить кодировку файла")
        образец = текст[:8192]
        разделитель = ","
        try:
            разделитель = csv.Sniffer().sniff(образец, delimiters=";,\t").delimiter
        except Exception:
            if образец.count(";") > образец.count(","):
                разделитель = ";"
        ряды = [r for r in csv.reader(текст.splitlines(), delimiter=разделитель)]
    else:
        raise ValueError("Поддерживаются файлы .csv, .txt и .xlsx: %s" % os.path.basename(путь))

    ряды = [r for r in ряды if any(str(c).strip() for c in r)]
    if not ряды:
        raise ValueError("Файл пустой")
    заголовки = [str(c).strip() for c in ряды[0]]
    ширина = len(заголовки)
    строки = []
    for r in ряды[1:]:
        r = list(r) + [""] * (ширина - len(r))
        строки.append({заголовки[i]: str(r[i]).strip() for i in range(ширина)})
    return заголовки, строки


def _число(значение):
    s = str(значение).strip().replace("\u00a0", "").replace(" ", "")
    if not s:
        return None
    s = s.replace(",", ".")
    try:
        x = float(s)
    except ValueError:
        return None
    if math.isnan(x) or math.isinf(x):
        return None
    return x


def _подготовить(колонки, строки):
    числовые = []
    for имя in колонки:
        значения = [s.get(имя, "") for s in строки]
        непустые = [v for v in значения if v not in ("", "None", "null", "NULL", "-")]
        if not непустые:
            continue
        числа = [_число(v) for v in непустые]
        доля = sum(1 for x in числа if x is not None) / len(непустые)
        if доля >= 0.7:
            числовые.append(имя)
    return числовые


def _статистика(имя, строки):
    числа = []
    пропусков = 0
    for s in строки:
        x = _число(s.get(имя, ""))
        if x is None:
            пропусков += 1
        else:
            числа.append(x)
    if not числа:
        return None
    return {
        "колонка": имя,
        "значений": len(числа),
        "пропусков": пропусков,
        "минимум": round(min(числа), 4),
        "максимум": round(max(числа), 4),
        "среднее": round(statistics.mean(числа), 4),
        "медиана": round(statistics.median(числа), 4),
    }


def _аномалии(имя, строки, предел=10):
    пары = []
    for i, s in enumerate(строки, 1):
        x = _число(s.get(имя, ""))
        if x is not None:
            пары.append((i, x))
    if len(пары) < 8:
        return {"колонка": имя, "выбросов": 0, "примеры": []}
    числа = sorted(x for _, x in пары)
    q1 = statistics.quantiles(числа, n=4)[0]
    q3 = statistics.quantiles(числа, n=4)[2]
    iqr = q3 - q1
    низ, верх = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    выбросы = [(i, x) for i, x in пары if x < низ or x > верх]
    примеры = ["строка %d: %s = %s" % (i, имя, _красиво(x)) for i, x in выбросы[:предел]]
    return {
        "колонка": имя,
        "границы": "[%s; %s]" % (_красиво(низ), _красиво(верх)),
        "выбросов": len(выбросы),
        "примеры": примеры,
    }


def _красиво(x):
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return ("%.4f" % x).rstrip("0").rstrip(".")


def _общий_префикс(a, b):
    п = 0
    for x, y in zip(a, b):
        if x != y:
            break
        п += 1
    return п


def _найди_колонку(слово, колонки):
    слово = слово.strip().lower().strip(".,:;")
    без_пробелов = слово.replace(" ", "").replace("_", "")
    для = []
    for имя in колонки:
        если = имя.strip().lower()
        низкое = если.replace(" ", "").replace("_", "")
        if слово == если or без_пробелов == низкое:
            return имя
        для.append(имя)
    если_вхождение = [имя for имя in для
                      if без_пробелов and без_пробелов in имя.strip().lower().replace(" ", "").replace("_", "")]
    if если_вхождение:
        return если_вхождение[0]
    кандидаты = []
    for имя in для:
        низкое = имя.strip().lower().replace(" ", "").replace("_", "")
        п = _общий_префикс(без_пробелов, низкое)
        короче = min(len(без_пробелов), len(низкое))
        if короче >= 3 and п >= 4 and п >= короче * 0.7:
            кандидаты.append(имя)
    return кандидаты[0] if кандидаты else None


def _ответить(вопрос, колонки, числовые, строки):
    q = (вопрос or "").strip()

    def колонку(слово):
        имя = _найди_колонку(слово, колонки)
        if имя is None:
            raise KeyError("Не понял колонку «%s». Есть колонки: %s" % (слово.strip(), ", ".join(колонки)))
        return имя

    def попытка(паттерн, флаг=re.IGNORECASE):
        return re.search(паттерн, q, флаг)

    if попытка(r"^(?:сколько|число)\s+строк\s*(?:всего|в файле)?\s*[?.!]*$") or попытка(r"^всего\s+строк(?:\s+в файле)?\s*[?.!]*$"):
        return "Строк в файле: %d" % len(строки), {"строк": len(строки)}

    m = попытка(r"(?:сколько|число).*?(?:где|при|если)\s*([^=]+?)\s*(?:=|равно)\s*(.+)$")
    if m:
        имя = колонку(m.group(1))
        оригинал = m.group(2).strip().strip("'\"")
        попало = [s for s in строки if s.get(имя, "").strip().lower() == оригинал.lower()]
        x = _число(оригинал)
        if not попало and x is not None and имя in числовые:
            попало = [s for s in строки if _число(s.get(имя, "")) == x]
        return "Строк, где %s = «%s»: %d из %d" % (имя, оригинал, len(попало), len(строки)), {"строк": len(попало)}

    m = попытка(r"(.+?)\s*(?:больше|>)\s*([\d.,]+)$")
    if m:
        имя = колонку(m.group(1))
        порог = _число(m.group(2))
        числа = [x for x in (_число(s.get(имя, "")) for s in строки) if x is not None]
        если = len([x for x in числа if x > порог])
        return "Строк, где %s больше %s: %d из %d" % (имя, _красиво(порог), если, len(числа)), {"строк": если}
    m = попытка(r"(.+?)\s*(?:меньше|<)\s*([\d.,]+)$")
    if m:
        имя = колонку(m.group(1))
        порог = _число(m.group(2))
        числа = [x for x in (_число(s.get(имя, "")) for s in строки) if x is not None]
        если = len([x for x in числа if x < порог])
        return "Строк, где %s меньше %s: %d из %d" % (имя, _красиво(порог), если, len(числа)), {"строк": если}

    m = попытка(r"уникальн\w*\s+(?:по\s+)?(.+)$")
    if m:
        имя = колонку(m.group(1))
        счёт = {}
        for s in строки:
            v = s.get(имя, "") or "(пусто)"
            счёт[v] = счёт.get(v, 0) + 1
        топ = sorted(счёт.items(), key=lambda kv: -kv[1])[:10]
        текст = "Уникальных значений в «%s»: %d. Топ: %s" % (
            имя, len(счёт), "; ".join("%s — %d" % (k, v) for k, v in топ))
        return текст, {"уникальных": len(счёт), "топ": dict(топ)}

    m = попытка(r"медиана\s+(?:по\s+)?(.+)$")
    if m:
        имя = колонку(m.group(1))
        if имя not in числовые:
            raise KeyError("Колонка «%s» не числовая — медиана считается только по числам" % имя)
        числа = [x for x in (_число(s.get(имя, "")) for s in строки) if x is not None]
        мед = statistics.median(числа)
        return "Медиана по «%s»: %s" % (имя, _красиво(мед)), {"медиана": мед}

    для_слов = (("средне(?:е|му)", statistics.mean, "среднее"),
                ("сумм(?:а|у)", sum, "сумма"),
                ("миним(?:ум|ума)|мин", min, "минимум"),
                ("максим(?:ум|ума)|макс", max, "максимум"))
    for слово, fn, метка in для_слов:
        m = попытка(r"(?:%s)\s+(?:по\s+)?(.+)$" % слово)
        if m:
            имя = колонку(m.group(1))
            if имя not in числовые:
                raise KeyError("Колонка «%s» не числовая — считаются только числа" % имя)
            числа = [x for x in (_число(s.get(имя, "")) for s in строки) if x is not None]
            знач = fn(числа)
            текст = "%s по «%s»: %s (значений: %d)" % (метка.capitalize(), имя, _красиво(знач), len(числа))
            return текст, {метка: знач}

    return "", {}


def _разобрать_строку(текст):
    if not isinstance(текст, str) or not текст.strip():
        return {}
    s = текст.strip().strip('"').strip("'").strip()
    if "||" in s:
        части = [p.strip().strip('"').strip("'") for p in s.split("||")]
        return {"файл": части[0], "вопрос": части[1] if len(части) > 1 else ""}
    if "=" in s and not s.lower().endswith((".csv", ".xlsx", ".xls", ".txt", ".xlsm")):
        поля = {}
        for кусок in s.split(";"):
            if "=" in кусок:
                к, з = кусок.split("=", 1)
                поля[к.strip().lower()] = з.strip()
        if "файл" in поля or "вопрос" in поля:
            return поля
    return {"файл": s, "вопрос": ""}


def run(вход=None, **kw):
    if isinstance(вход, str):
        вход = _разобрать_строку(вход)
    вход = dict(вход) if isinstance(вход, dict) else {}
    for _a in kw:
        if not вход.get(_a):
            вход[_a] = kw[_a]
    if not вход.get("файл") and kw.get("действие"):
        вход.update(_разобрать_строку(str(kw["действие"])))
    try:
        путь = (вход.get("файл") or "").strip().strip('"').strip("'").strip()
        вопрос = (вход.get("вопрос") or "").strip()
        if not путь:
            return {"ошибка": "Не указан файл. Укажи путь к CSV или Excel"}
        if not os.path.isfile(путь):
            return {"ошибка": "Файл не существует: %s" % путь}

        колонки, строки = _прочитать(путь)
        if not строки:
            return {"ошибка": "В файле нет строк с данными"}
        числовые = _подготовить(колонки, строки)

        сводка = [s for s in (_статистика(имя, строки) for имя in числовые) if s]
        аномалии = [a for a in (_аномалии(имя, строки) for имя in числовые) if a["выбросов"] > 0]

        текст = ""
        доп = {}
        if вопрос:
            текст, доп = _ответить(вопрос, колонки, числовые, строки)
            if not текст:
                текст = ("Не понял вопрос. Примеры: «среднее Сумма», «сколько строк где "
                         "Регион = Москва», «уникальные Статус», «Сумма больше 1000». "
                         "Числовые колонки: %s" % (", ".join(числовые) if числовые else "нет"))
        else:
            части = ["Файл: %s — строк: %d, колонок: %d" % (os.path.basename(путь), len(строки), len(колонки)),
                     "Колонки: %s" % ", ".join(колонки)]
            if сводка:
                части.append("Числовые:")
                for s in сводка:
                    части.append("  • %s: мин %s, макс %s, среднее %s, медиана %s, пропусков %d" % (
                        s["колонка"], _красиво(s["минимум"]), _красиво(s["максимум"]),
                        _красиво(s["среднее"]), _красиво(s["медиана"]), s["пропусков"]))
            if аномалии:
                части.append("Аномалии (правило IQR):")
                for a in аномалии:
                    части.append("  • %s: выбросов %d, границы %s. Примеры: %s" % (
                        a["колонка"], a["выбросов"], a["границы"], "; ".join(a["примеры"][:3])))
            текст = "\n".join(части)

        выход = {"ответ": текст, "строк": len(строки), "колонки": колонки}
        if сводка:
            выход["сводка"] = сводка
        if аномалии:
            выход["аномалии"] = аномалии
        выход.update(доп)
        return выход
    except KeyError as ошибка:
        return {"ошибка": str(ошибка).strip("'")}
    except Exception as ошибка:
        return {"ошибка": "%s: %s" % (type(ошибка).__name__, str(ошибка)[:200])}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)