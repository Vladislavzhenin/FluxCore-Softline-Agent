# -*- coding: utf-8 -*-
"""
FluxCore — Централизованный движок атомарной локализации (i18n).
Полная защита от нестыковок регистра, знаков препинания и длинных описаний.
Разбивает любой текст на токены и собирает перевод на лету.
"""
import json
import os
import re

БАЗА = os.path.dirname(os.path.abspath(__file__))
LANG_DIR = os.path.join(БАЗА, "languages")

# Активный язык приложения
язык = "русский"

# Хранилище загруженных пакетов из JSON-файлов
_ПАКЕТЫ = {}

# 1. ЕДИНЫЙ СЛОВАРЬ АТОМАРНЫХ БИЗНЕС-ПОНЯТИЙ (ДЛЯ СБОРКИ ПЕРЕВОДА ЛЮБОЙ СЛОЖНОСТИ)
_БАЗОВЫЙ_СЛОВАРЬ = {
    # Системные команды и интерфейс
    "обновить список": {"english": "Refresh list", "spanish": "Actualizar lista"},
    "настройки": {"english": "Settings", "spanish": "Ajustes"},
    "отзывы": {"english": "Feedback", "spanish": "Comentarios"},
    "инструкция": {"english": "Help", "spanish": "Ayuda"},
    "запустить": {"english": "Run", "spanish": "Ejecutar"},
    "открыть в отдельном окне": {"english": "Open in separate window", "spanish": "Abrir en ventana separada"},
    "обновить": {"english": "Refresh", "spanish": "Actualizar"},
    "← обычная панель": {"english": "← Main panel", "spanish": "← Panel principal"},
    "сбросить всё": {"english": "Reset all", "spanish": "Restablecer todo"},
    "отмена": {"english": "Cancel", "spanish": "Cancelar"},
    "выбрать…": {"english": "Browse…", "spanish": "Examinar…"},
    "выбрать": {"english": "Browse…", "spanish": "Examinar…"},
    "из темы": {"english": "From theme", "spanish": "De la plantilla"},
    "убрать": {"english": "Remove", "spanish": "Quitar"},
    "копировать": {"english": "Copy", "spanish": "Copiar"},
    "вставить": {"english": "Paste", "spanish": "Pegar"},
    "копировать результат": {"english": "Copy result", "spanish": "Copiar resultado"},
    "очистить": {"english": "Clear", "spanish": "Limpiar"},
    "инструменты": {"english": "Tools", "spanish": "Herramientas"},
    "инструменты и рецепты": {"english": "Tools and recipes", "spanish": "Herramientas y recetas"},
    "результат": {"english": "Result", "spanish": "Resultado"},
    "тема": {"english": "Theme", "spanish": "Tema"},
    "размер шрифта (8–18)": {"english": "Font size (8-18)", "spanish": "Tamaño de fuente (8-18)"},
    "размер окна (шxв)": {"english": "Window size (WxH)", "spanish": "Tamaño de ventana (AnхAl)"},
    "акцентный цвет": {"english": "Accent color", "spanish": "Color de acento"},
    "фоновая картинка": {"english": "Background image", "spanish": "Imagen de fondo"},
    "затеняющий": {"english": "dimming", "spanish": "atenuación"},
    "затеняющая": {"english": "dimming", "spanish": "atenuación"},
    "затемнение фона (0–90%)": {"english": "Background dim (0-90%)", "spanish": "Atenuación de fondo (0-90%)"},
    "язык интерфейса": {"english": "Interface language", "spanish": "Idioma de interfaz"},
    "сохранить": {"english": "Save", "spanish": "Guardar"},
    "выберите инструмент слева": {"english": "Select a tool from the left", "spanish": "Seleccione una herramienta de la izquierda"},
    "выбери инструмент слева": {"english": "Select a tool from the left", "spanish": "Seleccione una herramienta de la izquierda"},
    "файл поврежден": {"english": "File corrupted", "spanish": "Archivo dañado"},
    "собрать агента": {"english": "Build Agent", "spanish": "Construir agente"},

    # Сущности полей ввода и параметров (Вход / Выход)
    "вопрос": {"english": "question", "spanish": "pregunta"},
    "запрос": {"english": "query", "spanish": "consulta"},
    "текст": {"english": "text", "spanish": "texto"},
    "тема": {"english": "subject", "spanish": "tema"},
    "результат": {"english": "result", "spanish": "resultado"},
    "статус": {"english": "status", "spanish": "estado"},
    "сообщение": {"english": "message", "spanish": "mensaje"},
    "товар": {"english": "item", "spanish": "artículo"},
    "количество": {"english": "quantity", "spanish": "cantidad"},
    "цена": {"english": "price", "spanish": "precio"},
    "организация": {"english": "organization", "spanish": "organización"},
    "инструмент": {"english": "tool", "spanish": "herramienta"},
    "действие": {"english": "action", "spanish": "acción"},
    "имя": {"english": "name", "spanish": "nombre"},
    "описание": {"english": "description", "spanish": "descripción"},
    "способности": {"english": "capabilities", "spanish": "capacidades"},
    "шаблоны": {"english": "templates", "spanish": "plantillas"},
    "задача": {"english": "task", "spanish": "tarea"},
    "номер": {"english": "number", "spanish": "número"},
    "кем": {"english": "by whom", "spanish": "por quién"},
    "от": {"english": "from", "spanish": "de"},
    "кому": {"english": "to", "spanish": "a"},
    "папка": {"english": "folder", "spanish": "carpeta"},
    "вывода": {"english": "output", "spanish": "de salida"},
    "куда": {"english": "where to", "spanish": "dónde"},
    "адрес": {"english": "address", "spanish": "dirección"},
    "модель": {"english": "model", "spanish": "modelo"},
    "промпт": {"english": "prompt", "spanish": "prompt"},
    "системная": {"english": "system", "spanish": "de sistema"},
    "роль": {"english": "role", "spanish": "rol"},
    "апи": {"english": "API", "spanish": "API"},
    "ключ": {"english": "key", "spanish": "clave"},
    "таймаут": {"english": "timeout", "spanish": "tiempo de espera"},
    "секунд": {"english": "seconds", "spanish": "segundos"},
    "ждать": {"english": "wait", "spanish": "esperar"},
    "ответа": {"english": "response", "spanish": "respuesta"},
    "правила": {"english": "rules", "spanish": "reglas"},
    "вставки": {"english": "inserts", "spanish": "inserciones"},
    "проверки": {"english": "checks", "spanish": "verificaciones"},
    "методичка": {"english": "glossary", "spanish": "glosario"},
    "форматы": {"english": "formats", "spanish": "formatos"},
    "файлы": {"english": "files", "spanish": "archivos"},
    "найти": {"english": "find", "spanish": "buscar"},
    "нет": {"english": "no / exclude", "spanish": "no / excluir"},
    "читает csv или excel: сводка по колонкам, аномалии и ответ на вопрос обычным языком": {"english": "Reads CSV or Excel: column summary, anomalies and answers questions in plain language", "spanish": "Lee CSV o Excel: resumen de columnas, anomalías y respuestas a preguntas en lenguaje sencillo"},
    "файл (путь к csv или excel):": {"english": "File (Path to CSV or Excel file):", "spanish": "Archivo (Ruta al archivo CSV o Excel):"},
    "question (среднее/сумма/мин/макс по колонке, «сколько »):": {"english": "Question (mean/sum/min/max by column, 'how many'):", "spanish": "Pregunta (promedio/suma/mín/máx por columna, 'cuántos'):"},
    "справка": {"english": "Help", "spanish": "Ayuda"},
    "открыть в отдельном окне": {"english": "Open in separate window", "spanish": "Abrir en ventana separada"},
    "собрать agent": {"english": "Build Agent", "spanish": "Construir agente"},
    "собрать агента": {"english": "Build Agent", "spanish": "Construir agente"},
    "по": {"english": "by", "spanish": "por"},
    "и": {"english": "and", "spanish": "y"},
    "базе": {"english": "database", "spanish": "base de datos"},
    "базы": {"english": "database", "spanish": "base de datos"},
    "что": {"english": "what", "spanish": "qué"},
    "пишет": {"english": "writes", "spanish": "escribe"},
    "клиент": {"english": "client", "spanish": "cliente"},
    "что пишет клиент": {"english": "what the client writes", "spanish": "lo que escribe el cliente"},
    "отчет по данным": {"english": "Data Report", "spanish": "Informe de Datos"},
    "отчет_по_данным": {"english": "Data Report", "spanish": "Informe de Datos"},
    "среднее": {"english": "mean", "spanish": "promedio"},
    "сумма": {"english": "sum", "spanish": "suma"},
    "мин": {"english": "min", "spanish": "mín"},
    "макс": {"english": "max", "spanish": "máx"},
    "по колонке": {"english": "by column", "spanish": "por columna"},
    "колонке": {"english": "column", "spanish": "columna"},
    # Технический атомарный словник для сборки длинных описаний
    "анализирует": {"english": "analyzes", "spanish": "analiza"},
    "подбирает": {"english": "selects", "spanish": "selecciona"},
    "цены": {"english": "prices", "spanish": "precios"},
    "базе": {"english": "database", "spanish": "base de datos"},
    "базы": {"english": "database", "spanish": "base de datos"},
    "формирует": {"english": "generates", "spanish": "genera"},
    "кп": {"english": "commercial offer", "spanish": "oferta comercial"},
    "шаги": {"english": "steps", "spanish": "pasos"},
    "рецепта": {"english": "recipe", "spanish": "receta"},
    "динамически": {"english": "dynamically", "spanish": "dinámicamente"},
    "субд": {"english": "DBMS", "spanish": "DBMS"},
    "база": {"english": "database", "spanish": "base de datos"},
    "обращение": {"english": "request", "spanish": "solicitud"},
    "языковой": {"english": "language", "spanish": "de lenguaje"},
    "модели": {"english": "model", "spanish": "modelo"},
    "модели, например": {"english": "model name, e.g.", "spanish": "modelo, ej."},
    "модели по": {"english": "model via", "spanish": "modelo por"},
    "локальный": {"english": "local", "spanish": "local"},
    "используется": {"english": "used", "spanish": "usado"},
    "как": {"english": "as", "spanish": "como"},
    "мозг": {"english": "brain", "spanish": "cerebro"},
    "агента": {"english": "agent", "spanish": "del agente"},
    "агентов": {"english": "agents", "spanish": "de agentes"},
    "добавить": {"english": "add", "spanish": "añadir"},
    "список": {"english": "list", "spanish": "lista"},
    "статьи": {"english": "article", "spanish": "artículo"},
    "статьи (для": {"english": "article (for", "spanish": "artículo (para"},
    "импорт": {"english": "import", "spanish": "importar"},
    "чтение": {"english": "read", "spanish": "lectura"},
    "экспорт": {"english": "export", "spanish": "exportar"},
    "механизм": {"english": "mechanism", "spanish": "mecanismo"},
    "передачи": {"english": "transferring", "spanish": "transferencia"},
    "задач": {"english": "tasks", "spanish": "tareas"},
    "между": {"english": "between", "spanish": "entre"},
    "отправляет": {"english": "sends", "spanish": "envía"},
    "другому": {"english": "to another", "spanish": "a otro"},
    "тот": {"english": "which", "spanish": "quien"},
    "берет": {"english": "takes", "spanish": "toma"},
    "ее": {"english": "it", "spanish": "la"},
    "в": {"english": "to", "spanish": "en"},
    "работу": {"english": "work", "spanish": "trabajo"},
    "возвращает": {"english": "returns", "spanish": "devuelve"},
    "статусы": {"english": "statuses", "spanish": "estados"},
    "новая": {"english": "new", "spanish": "nueva"},
    "завершена": {"english": "completed", "spanish": "completada"},
    "рядом": {"english": "next", "spanish": "junto"},
    "инструментом": {"english": "tool", "spanish": "al instrumento"},
    "передать": {"english": "transfer", "spanish": "transferir"},
    "отправителя": {"english": "sender", "spanish": "remitente"},
    "нужно": {"english": "needed", "spanish": "necesario"},
    "делать": {"english": "do", "spanish": "hacer"},
    "взять": {"english": "take", "spanish": "tomar"},
    "завершить": {"english": "complete", "spanish": "completar"},
    "итог": {"english": "output", "spanish": "resultado"},
    "общий": {"english": "general", "spanish": "general"},
    "журнал": {"english": "log", "spanish": "registro"},
    "действий": {"english": "actions", "spanish": "acciones"},
    "запись": {"english": "recording", "spanish": "registro"},
    "события": {"english": "event", "spanish": "evento"},
    "со»:": {"english": "with:", "spanish": "con:"},
    "временем": {"english": "time", "spanish": "tiempo"},
    "история": {"english": "history", "spanish": "historial"},
    "фильтром": {"english": "filter", "spanish": "filtro"},
    "поиском": {"english": "search", "spanish": "búsqueda"},
    "событию": {"english": "event", "spanish": "evento"},
    "лимитом": {"english": "limit", "spanish": "límite"},
    "очистка": {"english": "clearing", "spanish": "limpieza"},
    "истории": {"english": "history", "spanish": "historial"},
    "произошло": {"english": "happened", "spanish": "ocurrió"},
    "сколько": {"english": "how many", "spanish": "cuántos"},
    "последних": {"english": "recent", "spanish": "recientes"},
    "записей": {"english": "records", "spanish": "registros"},
    "показать": {"english": "show", "spanish": "mostrar"},
    "создает": {"english": "creates", "spanish": "crea"},
    "новую": {"english": "new", "spanish": "nueva"},
    "копию": {"english": "copy", "spanish": "copia"},
    "документа": {"english": "document", "spanish": "documento"},
    "пары": {"english": "pairs", "spanish": "pares"},
    "через": {"english": "separated by", "spanish": "separados por"},
    "пустая": {"english": "empty", "spanish": "vacío"},
    "замена": {"english": "replacement", "spanish": "reemplazo"},
    "после": {"english": "after", "spanish": "después"},
    "до": {"english": "before", "spanish": "antes"},
    "якорь": {"english": "anchor", "spanish": "ancla"},
    "сохранить;": {"english": "save;", "spanish": "guardar;"},
    "пусто": {"english": "empty", "spanish": "vacío"},
    "подпапка": {"english": "subfolder", "spanish": "subcarpeta"},
    "изменено": {"english": "changed", "spanish": "modificado"},
    "например": {"english": "e.g.", "spanish": "ej."},
    "задания": {"english": "task", "spanish": "tarea"},
    "строка": {"english": "string", "spanish": "cadena"},
    "вида": {"english": "like", "spanish": "tipo"},
    "несколько": {"english": "multiple", "spanish": "varios"},
    "слово": {"english": "word", "spanish": "palabra"},
    "которые": {"english": "which", "spanish": "que"},
    "должны": {"english": "must", "spanish": "deben"},
    "быть": {"english": "exist", "spanish": "estar"},
    "запрещенные": {"english": "prohibited", "spanish": "prohibidos"},
    "отсутствовать": {"english": "be absent", "spanish": "estar ausentes"},
    "быть не должно": {"english": "must not exist", "spanish": "no deben estar"},
    "читает": {"english": "reads", "spanish": "lee"},
    "сводку": {"english": "summary", "spanish": "resumen"},
    "предупреждений": {"english": "warnings", "spanish": "advertencias"},
    "инфо": {"english": "info", "spanish": "info"},
    "строк": {"english": "lines", "spanish": "líneas"},
    "топ": {"english": "top", "spanish": "top"},
    "частых": {"english": "frequent", "spanish": "frecuentes"},
    "сообщений": {"english": "messages", "spanish": "mensajes"},
    "последний": {"english": "last", "spanish": "último"},
    "инцидент": {"english": "incident", "spanish": "incidente"},
    "чистым": {"english": "clean", "spanish": "limpio"},
    "сверяет": {"english": "checks", "spanish": "verifica"},
    "обязательные": {"english": "required", "spanish": "obligatorios"},
    "поля": {"english": "fields", "spanish": "campos"},
    "лимиты": {"english": "limits", "spanish": "límites"},
    "мин/макс": {"english": "min/max", "spanish": "mín/máx"},
    "вердикт": {"english": "verdict", "spanish": "veredicto"},
    "пройдено/не пройдено": {"english": "passed/failed", "spanish": "aprobado/fallido"},
    "нарушений": {"english": "violations", "spanish": "violaciones"},
    "словарь": {"english": "dictionary", "spanish": "diccionario"},
    "указанные": {"english": "specified", "spanish": "especificados"},
    "целей": {"english": "targets", "spanish": "objetivos"},
    "цели": {"english": "targets", "spanish": "objetivos"},
    "цель": {"english": "target", "spanish": "objetivo"},
    "разбирает": {"english": "parses", "spanish": "analiza"},
    "клиента": {"english": "client", "spanish": "del cliente"},
    "тональность": {"english": "sentiment", "spanish": "sentimiento"},
    "срочность": {"english": "urgency", "spanish": "urgencia"},
    "заказ": {"english": "order", "spanish": "pedido"},
    "контакты": {"english": "contacts", "spanish": "contactos"},
    "ответа": {"english": "response", "spanish": "de respuesta"},
    "ведет": {"english": "keeps", "spanish": "mantiene"},
    "реестр": {"english": "registry", "spanish": "registro"},
    "регистрация": {"english": "registration", "spanish": "registro"},
    "умеет": {"english": "can do", "spanish": "puede hacer"},
    "исполнителя": {"english": "executor", "spanish": "ejecutor"},
    "всех": {"english": "all", "spanish": "todos"},
    "проверка": {"english": "check", "spanish": "verificación"},
    "живости": {"english": "liveness", "spanish": "vitalidad"},
    "пинг/жив": {"english": "ping/alive", "spanish": "ping/vivo"},
    "слой": {"english": "layer", "spanish": "capa"},
    "памяти": {"english": "memory", "spanish": "de memoria"},
    "мультиагентной": {"english": "multi-agent", "spanish": "multiagente"},
    "среды": {"english": "environment", "spanish": "entorno"},
    "факты": {"english": "facts", "spanish": "hechos"},
    "находят": {"english": "find", "spanish": "encuentran"},
    "устойчив": {"english": "resistant", "spanish": "resistente"},
    "падежам": {"english": "cases", "spanish": "casos"},
    "устойчивому": {"english": "stable", "spanish": "estable"},
    "префиксу": {"english": "prefix", "spanish": "prefijo"},
    "извлекает": {"english": "extracts", "spanish": "extrae"},
    "ключевые": {"english": "key", "spanish": "clave"},
    "договора": {"english": "contract", "spanish": "contrato"},
    "даты": {"english": "dates", "spanish": "fechas"},
    "суммы": {"english": "amounts", "spanish": "montos"},
    "рублях": {"english": "rubles", "spanish": "rublos"},
    "инн": {"english": "TIN", "spanish": "TIN"},
    "телефоны": {"english": "phones", "spanish": "teléfonos"},
    "напрямую": {"english": "directly", "spanish": "directamente"},
    "конвертирует": {"english": "converts", "spanish": "convierte"},
    "старые": {"english": "old", "spanish": "viejos"},
    "установленный": {"english": "installed", "spanish": "instalado"},
    "оригиналы": {"english": "originals", "spanish": "originales"},
    "трогает": {"english": "touches", "spanish": "toca"},
    "пути": {"english": "paths", "spanish": "rutas"},
    "кавычками": {"english": "quotes", "spanish": "comillas"},
    "класть": {"english": "place", "spanish": "colocar"},
    "результаты": {"english": "results", "spanish": "resultados"},
    "умолчан": {"english": "default", "spanish": "por defecto"},
    "определяет": {"english": "determines", "spanish": "determina"},
    "следующий": {"english": "next", "spanish": "siguiente"},
    "шаг": {"english": "step", "spanish": "paso"},
    "корпоративного": {"english": "corporate", "spanish": "corporativo"},
    "процесса": {"english": "process", "spanish": "del proceso"},
    "согласовано": {"english": "approved", "spanish": "aprobado"},
    "доработку": {"english": "revision", "spanish": "revisión"},
    "эскалация": {"english": "escalation", "spanish": "escalada"},
    "руководителю": {"english": "manager", "spanish": "al gerente"},
    "находит": {"english": "finds", "spanish": "encuentra"},
    "папке": {"english": "folder", "spanish": "carpeta"},
    "глубина": {"english": "depth", "spanish": "profundidad"},
    "одном": {"english": "single", "spanish": "un solo"},
    "файле": {"english": "file", "spanish": "archivo"},
    "отбрасывая": {"english": "discarding", "spanish": "descartando"},
    "прошлых": {"english": "previous", "spanish": "anteriores"},
    "прогонов": {"english": "runs", "spanish": "ejecuciones"},
    "запятую": {"english": "comma", "spanish": "coma"},
    "блок": {"english": "block", "spanish": "bloque"}
}

# 2. МЕЖДУНАРОДНАЯ БАЗА ИМЕН ИНСТРУМЕНТОВ ДЛЯ ЛЕВОГО СПИСКА
_ПЕРЕВОД_ИНСТРУМЕНТОВ = {
    "ии_агент_softline_v1": {"english": "AI Agent Softline v1", "spanish": "Agente IA Softline v1"},
    "анализ_данных": {"english": "Data Analysis", "spanish": "Análisis de Datos"},
    "база_знаний": {"english": "Knowledge Base", "spanish": "Base de Conocimiento"},
    "генератор_кп": {"english": "Quote Generator", "spanish": "Generador de Cotizaciones"},
    "quote_generator": {"english": "Quote Generator", "spanish": "Generador de Cotizaciones"},
    "делегирование": {"english": "Delegation", "spanish": "Delegación"},
    "журнал_действий": {"english": "Action Log", "spanish": "Registro de Acciones"},
    "action_log": {"english": "Action Log", "spanish": "Registro de Acciones"},
    "замена_в_документе": {"english": "Replace in Document", "spanish": "Reemplazar en Documento"},
    "запрос_к_модели": {"english": "Model Query", "spanish": "Consulta de Modelo"},
    "model_query": {"english": "Model Query", "spanish": "Consulta de Modelo"},
    "извлечение_данных": {"english": "Data Extraction", "spanish": "Extracción de Datos"},
    "конвертация_офис": {"english": "Office Conversion", "spanish": "Conversión de Oficina"},
    "маршрут_процесса": {"english": "Process Route", "spanish": "Ruta del Proceso"},
    "найти_шаблоны": {"english": "Find Templates", "spanish": "Buscar Plantillas"},
    "отчёт_по_данным": {"english": "Data Report", "spanish": "Informe de Datos"},
    "память_агентов": {"english": "Agent Memory", "spanish": "Memoria de Agentes"},
    "парсер_лидов": {"english": "Lead Parser", "spanish": "Analizador de Leads"},
    "lead_parser": {"english": "Lead Parser", "spanish": "Analizador de Leads"},
    "план_устранения": {"english": "Fix Plan", "spanish": "Plan de Corrección"},
    "поиск_похожих_инцидентов": {"english": "Similar Incident Search", "spanish": "Buscar Incidentes Similares"},
    "почта_агентов": {"english": "Agent Mail", "spanish": "Correo de Agentes"},
    "проверка_документа": {"english": "Document Check", "spanish": "Verificación de Documento"},
    "document_check": {"english": "Document Check", "spanish": "Verificación de Documento"},
    "проверка_правил": {"english": "Rule Check", "spanish": "Verificación de Reglas"},
    "rule_check": {"english": "Rule Check", "spanish": "Verificación de Reglas"},
    "разбор_задачи": {"english": "Task Analysis", "spanish": "Análisis de Tareas"},
    "task_analysis": {"english": "Task Analysis", "spanish": "Análisis de Tareas"},
    "разбор_логов": {"english": "Log Analysis", "spanish": "Análisis de Registros"},
    "разбор_обращения": {"english": "Ticket Analysis", "spanish": "Análisis de Tickets"},
    "ticket_analysis": {"english": "Ticket Analysis", "spanish": "Análisis de Tickets"},
    "реестр_агентов": {"english": "Agent Registry", "spanish": "Registro de Agentes"},
    "agent_registry": {"english": "Agent Registry", "spanish": "Registro de Agentes"}
}


def _загрузить_языки():
    """Сканирует внешнюю директорию плагинов JSON."""
    global _ПАКЕТЫ
    _ПАКЕТЫ.clear()
    if os.path.isdir(LANG_DIR):
        for файл in os.listdir(LANG_DIR):
            if файл.endswith(".json"):
                имя = os.path.splitext(файл)[0].strip()
                _ПАКЕТЫ[имя.lower()] = {"__оригинал__": имя}


_загрузить_языки()
_ТЕМЫ = {"тёмная": "Dark", "светлая": "Light", "серая": "Gray", "неон": "Neon", "космос": "Space"}
_ТЕМЫ_НАЗАД = {v: k for k, v in _ТЕМЫ.items()}


def _перевести_текст(т, ланг):
    """Гибридный переводчик. Сначала ищет строку целиком, при неуспехе переводит по токенам."""
    текущий_ланг = str(ланг).lower().strip()
    if текущий_ланг == "русский":
        return т

    целевой_тег = "spanish" if "испан" in текущий_ланг else "english"
    строка_сырая = str(т).strip()
    строка_низ = строка_сырая.lower().replace("ё", "е")

    # 1. Резервный точечный поиск по имени инструмента
    if строка_низ in _ПЕРЕВОД_ИНСТРУМЕНТОВ:
        return _ПЕРЕВОД_ИНСТРУМЕНТОВ[строка_низ][целевой_тег]

    # 2. Ищем СТРОКУ ЦЕЛИКОМ в словаре базовых понятий (чтобы описания не ломались)
    if строка_низ in _БАЗОВЫЙ_СЛОВАРЬ:
        return _БАЗОВЫЙ_СЛОВАРЬ[строка_низ][целевой_тег]
    if строка_сырая in _БАЗОВЫЙ_СЛОВАРЬ:
        return _БАЗОВЫЙ_СЛОВАРЬ[строка_сырая][целевой_тег]

    # 3. Если точной строки нет — включаем атомарный пословный разбор
    токены = re.findall(r"[\w]+|[^\w\s]|\s+", строка_сырая)
    результат_сборки = []

    заглавная = True
    for токен in токены:
        if токен.isspace():
            результат_сборки.append(токен)
            continue

        ключ_словаря = токен.lower().replace("ё", "е")
        if ключ_словаря in _БАЗОВЫЙ_СЛОВАРЬ:
            перевод_слова = _БАЗОВЫЙ_СЛОВАРЬ[ключ_словаря][целевой_тег]
            if заглавная:
                перевод_слова = перевод_слова.capitalize()
                заглавная = False
            результат_сборки.append(перевод_слова)
        else:
            if токен in (".", "!", "?", ":", "-"):
                заглавная = True
            результат_сборки.append(токен)
            if токен.isalnum():
                заглавная = False

    return "".join(результат_сборки)

def имя_инструмента(имя):
    if язык == "русский":
        return имя.replace("_", " ").capitalize() if имя != "ИИ_Агент_Softline_v1" else имя
    return _перевести_текст(имя, язык)


def инструмент_настоящее_имя(видимое_имя):
    if язык == "русский": return видимое_имя
    тег = "spanish" if "испан" in язык else "english"
    for настоящее, блок in _ПЕРЕВОД_ИНСТРУМЕНТОВ.items():
        if тег in блок and str(блок[тег]).lower().strip() == str(видимое_имя).lower().strip():
            return настоящее
    return видимое_имя


def имя_поля(pole): return _перевести_текст(pole, язык)


def языковой_опис(опис):
    if язык == "русский" or not isinstance(опис, dict): return опис
    результат = dict(опис)
    for к in ("имя", "что_делает", "инструкция"):
        if к in результат and isinstance(результат[к], str):
            результат[к] = _перевести_текст(результат[к], язык)
    for к in ("вход", "выход"):
        if к in результат and isinstance(результат[к], dict):
            результат[к] = {поле: (_перевести_текст(v, язык) if isinstance(v, str) else v) for поле, v in
                            результат[к].items()}
    return результат


def тр(строка): return _перевести_текст(строка, язык)


def установить(название):
    global язык
    язык = str(название or "русский").lower().strip()


def допустимый(значение):
    _загрузить_языки()
    низ = str(значение).lower().strip()
    if низ == "русский" or низ in _ПАКЕТЫ: return низ
    return "русский"


def visible_languages():
    _загрузить_языки()
    список = ["русский"]
    for код, пакет in _ПАКЕТЫ.items():
        список.append(пакет.get("__оригинал__", код))
    return список


def видимое_имя_темы(т):
    if язык.lower() in ("английский", "english", "испанский", "spanish"): return _ТЕМЫ.get(т, т)
    return т


def видимые_темы(список): return [видимое_имя_темы(t) for t in список]


def настоящая_тема(видимое): return _ТЕМЫ_НАЗАД.get(видимое, видимое)


def импортировать_язык(путь_к_файлу):
    import shutil
    if not путь_к_файлу or not os.path.exists(путь_к_файлу): return False, "Файл не найден"
    имя = os.path.basename(путь_к_файлу)
    try:
        os.makedirs(LANG_DIR, exist_ok=True)
        shutil.copy2(путь_к_файлу, os.path.join(LANG_DIR, имя))
        _загрузить_языки()
        return True, os.path.splitext(имя)[0].strip()
    except Exception as e:
        return False, str(e)