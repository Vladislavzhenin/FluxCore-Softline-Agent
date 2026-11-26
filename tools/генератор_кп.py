# -*- coding: utf-8 -*-
import re
import sqlite3

ОПИСАНИЕ = {
    "имя": "генератор_кп",
    "что_делает": "Динамически подбирает цены из СУБД SQL (база softline_db) и формирует КП",
    "вход": {"товар": "название", "количество": "шт", "цена": "руб", "организация": "название"},
    "выход": {"кп": "текст КП"}
}

DB_FILE = "softline_prices.db"

def _инициализировать_базу_если_нужно():
    """Автоматически создает базу данных и таблицу при первом запуске, если её нет"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS price_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                software_name TEXT UNIQUE NOT NULL,
                price_per_unit INTEGER NOT NULL
            );
        """)
        # Наполняем базу тарифами
        цены = [
            ('kaspersky', 1500),
            ('microsoft', 4500),
            ('astra', 3200),
            ('криптопро', 2100),
            ('1c', 8500),
            ('dr.web', 1200)
        ]
        cursor.executemany("INSERT OR IGNORE INTO price_list (software_name, price_per_unit) VALUES (?, ?);", цены)
        conn.commit()
        conn.close()
    except Exception:
        pass

def _получить_цену_из_sql(название_софта):
    """Параметризованный запрос в локальную базу данных SQL"""
    try:
        _инициализировать_базу_если_нужно()
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # SQL-запрос для поиска подстроки
        query = "SELECT price_per_unit, software_name FROM price_list WHERE ? LIKE '%' || software_name || '%';"
        cursor.execute(query, (название_софта.lower(),))
        row = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if row:
            # row[0] - цена (1500), row[1] - название (kaspersky)
            return int(row[0]), str(row[1]).upper()
    except Exception:
        pass
    return None

def run(вход):
    в = вход if isinstance(вход, dict) else {}
    
    товар_сырой = str(в.get('товар', 'ПО')).lower().strip()
    организация = в.get('организация', 'Клиент')
    
    try:
        кол_текст = re.sub(r"\D", "", str(в.get('количество', '1')))
        количество = int(кол_текст) if кол_текст else 1
    except Exception:
        количество = 1

    цена_за_один = 0
    имя_продукта = "Программное обеспечение"
    источник_данных = "Реляционная СУБД SQL (База: softline_db)"

    # 🚀 Извлекаем актуальную цену из реляционной СУБД SQL
    res = _получить_цену_из_sql(товар_сырой)
    if res:
        цена_за_один, имя_продукта = res
    else:
        # Резервный InMemory-вариант (Фолбэк)
        источник_данных = "Локальный InMemory-репозиторий (Фолбэк)"
        резерв = {"kaspersky": 1500, "microsoft": 4500, "astra": 3200, "криптопро": 2100, "1c": 8500, "dr.web": 1200}
        for ключ, цена_базовая in резерв.items():
            if ключ in товар_сырой:
                цена_за_один = цена_базовая
                имя_продукта = ключ.upper()
                break

    if цена_за_один > 0:
        общая_сумма = цена_за_один * количество
        цена_вывод = f"{общая_сумма} руб. ({цена_за_один} руб./шт) [Источник: {источник_данных}]"
    else:
        имя_продукта = в.get('товар', 'ПО')
        цена_вывод = str(в.get('цена', 'Уточняется у менеджера'))

    текст = f"""
КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ
Поставщик: ПАО "Софтлайн"
Клиент: {организация}

Товар: Лицензии {имя_продукта}
Количество: {количество} шт.
Сумма: {цена_вывод} (с НДС)

С уважением, отдел продаж.
"""
    return {"кп": текст.strip()}