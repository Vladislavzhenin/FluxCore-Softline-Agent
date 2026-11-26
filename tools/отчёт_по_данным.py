# -*- coding: utf-8 -*-
"""Сводный отчёт по таблице (CSV или Excel): статистика колонок, аномалии по IQR, выводы."""
import csv
import statistics
import os
from collections import Counter

import tool_common

ОПИСАНИЕ = {
    "инструкция": "Сводный отчёт по таблице (csv/xlsx): статистика числовых колонок, топ категорийных, аномалии по правилу IQR, текстовые выводы. Поля: «файл» (обязательно), «сохранить» — необязательный путь для txt-версии отчёта. Пример: файл=C:\\данные\\продажи.csv; сохранить=C:\\отчёты\\март.txt. В ответе: «сводка», «аномалии», «выводы», «текст» (готовый отчёт), «путь_отчёта». Справка: вызовите со строкой «помощь».",
    "имя": "отчёт_по_данным",
    "что_делает": "Сводный отчёт по таблице (csv/xlsx): статистика числовых колонок, топ категорийных, аномалии по правилу IQR, выводы. Результат можно сохранить в txt.",
    "вход": {
        "файл": "путь к файлу таблицы (csv или xlsx)",
        "сохранить": "необязательно: путь для сохранения отчёта в txt",
    },
    "выход": {
        "статус": "ok или ошибка",
        "сводка": "список по колонкам",
        "аномалии": "список аномальных значений (IQR)",
        "выводы": "текстовые выводы",
        "текст": "готовый текст отчёта",
        "путь_отчёта": "куда сохранён txt (если сохраняли)",
        "предупреждение": "замечание (например, не удалось сохранить txt)",
        "сообщение": "текст ошибки, если статус = ошибка",
    },
    "english": {
        "инструкция": "Summary report for a table (csv/xlsx): statistics of numeric columns, top categorical ones, anomalies by the IQR rule, text conclusions. Fields: «файл» (required), «сохранить» — optional path for a txt version of the report. Example: файл=C:\\data\\sales.csv; сохранить=C:\\reports\\march.txt. In the answer: «сводка», «аномалии», «выводы», «текст» (ready report), «путь_отчёта». Help: call with the string «помощь».",
        "что_делает": "Summary report for a table (csv/xlsx): statistics of numeric columns, top categorical ones, IQR anomalies, conclusions. The result can be saved as txt.",
        "вход": {
            "файл": "path to the table file (csv or xlsx)",
            "сохранить": "optional: path to save the report as txt"
        },
        "выход": {
            "статус": "ok or error",
            "сводка": "list per column",
            "аномалии": "list of anomalous values (IQR)",
            "выводы": "text conclusions",
            "текст": "ready report text",
            "путь_отчёта": "where the txt was saved (if saved)",
            "предупреждение": "note (e.g. failed to save the txt)",
            "сообщение": "error text if статус = ошибка"
        }
    }
}


def _число(значение):
    текст = str(значение).replace("\u00a0", " ").strip()
    текст = текст.replace(" ", "")
    if not текст:
        return None
    текст = текст.replace(",", ".")
    try:
        return float(текст)
    except ValueError:
        return None


def _прочитать(путь):
    if not os.path.exists(путь):
        return None, "Файл не найден: %s" % путь
    расширение = os.path.splitext(путь)[1].lower()
    if расширение == ".csv":
        try:
            with open(путь, "rb") as f:
                образец = f.read(8192)
            разделитель = ";" if образец.count(b";") >= образец.count(b",") else ","
        except OSError as e:
            return None, "Не удалось прочитать CSV: %s" % e
        строки = None
        for кодировка in ("utf-8-sig", "cp1251"):
            try:
                with open(путь, "r", encoding=кодировка, newline="") as f:
                    строки = list(csv.reader(f, delimiter=разделитель))
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        if строки is None:
            return None, "Не удалось прочитать CSV: не удалось определить кодировку"
    elif расширение == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError:
            return None, "Для Excel нужен пакет openpyxl (pip install openpyxl). CSV работает без установки."
        try:
            книга = load_workbook(путь, read_only=True, data_only=True)
            строки = [list(r) for r in книга.active.iter_rows(values_only=True)]
            книга.close()
        except Exception as e:
            return None, "Не удалось прочитать Excel: %s" % e
    elif расширение == ".xls":
        return None, "Старый формат .xls не читается: пересохрани таблицу в .xlsx или CSV"
    else:
        return None, "Не работаю с расширением %s: поддерживаются csv и xlsx." % (расширение or "(без расширения)")
    строки = [r for r in строки if any(str(x or "").strip() for x in r)]
    if not строки:
        return None, "Файл пуст."
    шапка = [str(x or "").strip() for x in строки[0]]
    таблица = []
    for r in строки[1:]:
        строка = {}
        for i, имя in enumerate(шапка):
            if i < len(r):
                строка[имя] = r[i]
        таблица.append(строка)
    if not таблица:
        return None, "Файл пуст: есть только шапка, строк данных нет."
    return {"шапка": шапка, "данные": таблица}, None


def _выполнить(вход):
    путь = tool_common.срезать_кавычки(вход.get("файл") or "")
    сохранить = tool_common.срезать_кавычки(вход.get("сохранить") or "")
    if not путь:
        return {"статус": "ошибка", "сообщение": "Не указан путь к файлу таблицы."}
    таблица, ошибка = _прочитать(путь)
    if ошибка:
        return {"статус": "ошибка", "сообщение": ошибка}

    шапка, данные = таблица["шапка"], таблица["данные"]
    вывод = ["Отчёт по данным: %s" % os.path.basename(путь),
             "Строк данных: %d" % len(данные), ""]
    сводка, аномалии, выводы = [], [], []

    for колонка in шапка:
        if not колонка:
            continue
        значения, пусто = [], 0
        for строка in данные:
            сырое = строка.get(колонка)
            if сырое is None or str(сырое).strip() == "":
                пусто += 1
                значения.append(None)
                continue
            значения.append(_число(сырое))
        числа = [v for v in значения if v is not None]
        заполнено = len(значения) - пусто
        если_число = заполнено > 0 and len(числа) >= max(2, заполнено // 2)
        if если_число:
            статистика = {"минимум": min(числа), "максимум": max(числа),
                          "среднее": round(statistics.mean(числа), 2),
                          "медиана": round(statistics.median(числа), 2),
                          "пусто": пусто}
            if len(числа) >= 4:
                q1 = statistics.quantiles(числа, n=4)[0]
                q3 = statistics.quantiles(числа, n=4)[2]
                iqr = q3 - q1
                нижняя, верхняя = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                статистика["границы_нормы"] = [round(нижняя, 2), round(верхняя, 2)]
                for i, v in enumerate(значения):
                    if v is not None and (v < нижняя or v > верхняя):
                        аномалии.append({"колонка": колонка, "строка": i + 2,
                                         "значение": v})
            сводка.append({"колонка": колонка, "тип": "числовая",
                           "статистика": статистика})
            вывод.append("Числовая колонка «%s»: мин %s, макс %s, среднее %s, "
                         "медиана %s, пусто %d" % (
                             колонка, статистика["минимум"], статистика["максимум"],
                             статистика["среднее"], статистика["медиана"], пусто))
        else:
            счётчик = Counter()
            for строка in данные:
                сырое = строка.get(колонка)
                if сырое is None:
                    continue
                текст = str(сырое).strip()
                if текст:
                    счётчик[текст] += 1
            топ = счётчик.most_common(5)
            сводка.append({"колонка": колонка, "тип": "категорийная",
                           "топ": топ, "пусто": пусто})
            if топ:
                вывод.append("Категорийная колонка «%s»: уникальных %d, топ: %s" % (
                    колонка, len(счётчик),
                    ", ".join("%s (%d)" % (k, n) for k, n in топ)))
            else:
                вывод.append("Категорийная колонка «%s»: все значения пустые" % колонка)

    числовых = sum(1 for s in сводка if s["тип"] == "числовая")
    категорийных = len(сводка) - числовых
    выводы.append("Колонок проанализировано: %d (числовых %d, категорийных %d)."
                  % (len(сводка), числовых, категорийных))
    if аномалии:
        детали = ", ".join("«%s» строка %d" % (a["колонка"], a["строка"])
                           for a in аномалии[:5])
        если_ещё = "" if len(аномалии) <= 5 else " (и ещё %d)" % (len(аномалии) - 5)
        выводы.append("Аномальных значений: %d%s — проверь: %s."
                      % (len(аномалии), если_ещё, детали))
    else:
        выводы.append("Аномальных значений не найдено.")
    с_пропусками = [s for s in сводка if s["тип"] == "числовая"
                    and s["статистика"].get("пусто", 0) > 0]
    if с_пропусками:
        выводы.append("Есть пропуски в колонках: %s — реши, заполнять или игнорировать."
                      % ", ".join("«%s» (%d)" % (s["колонка"], s["статистика"]["пусто"])
                                  for s in с_пропусками))

    текст_отчёта = "\n".join(вывод + [""] + выводы)
    ответ = {"статус": "ok", "сводка": сводка, "аномалии": аномалии,
             "выводы": выводы, "текст": текст_отчёта}
    if сохранить:
        try:
            с_абс = os.path.abspath(сохранить)
            папка = os.path.dirname(с_абс)
            if not os.path.isdir(папка):
                ответ["предупреждение"] = "Не смог сохранить отчёт: папки %s нет" % папка
            else:
                with open(с_абс, "w", encoding="utf-8") as f:
                    f.write(текст_отчёта)
                ответ["путь_отчёта"] = с_абс
        except OSError as e:
            ответ["предупреждение"] = "Не смог сохранить отчёт в файл: %s" % e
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
        return {"статус": "ошибка",
                "сообщение": "%s: %s" % (type(ошибка).__name__, ошибка)}


run = tool_common.обернуть_справкой(ОПИСАНИЕ, run)