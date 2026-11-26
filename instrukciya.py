# -*- coding: utf-8 -*-
"""Справка приложения FluxCore на двух языках. Работает без интернета.

Самотест:  python instrukciya.py самотест
"""

_RU = [
    ("Начало работы",
     "1. Запустите FluxCore.exe (или скрипт панели: python dev_panel.py).\n"
     "2. Слева — список инструментов и агентов. Справа — описание и поля.\n"
     "3. Заполните поля и нажмите «Запустить». Результат появится ниже,\n"
     "   кнопка «Копировать результат» положит его в буфер обмена."),
    ("Инструменты",
     "Инструмент — одна операция: анализ таблицы, запрос к модели, конвертация.\n"
     "У каждого инструмента свои поля ввода: что писать, подсказывает подпись\n"
     "рядом с полем (например «файл (путь к CSV или Excel)» — нужен путь).\n"
     "«Открыть в отдельном окне» открывает инструмент в собственном окне:\n"
     "его размер и введённые значения запоминаются.\n"
     "«Обновить список» перечитывает папку tools — новые инструменты и агенты появятся сами."),
    ("Агенты",
     "Агент — это несколько инструментов, собранных в цепочку: шаг за шагом.\n"
     "Вы вводите данные один раз — получаете итог всей цепочки.\n\n"
     "«Вход агента» — это поля, которые вы заполните при запуске агента.\n"
     "Каждое поле — один вопрос агенту: путь к файлу, адрес почты, текст задания.\n"
     "Что писать, подсказывает подпись рядом с полем.\n"
     "Если полей входа нет — агент стартует сразу, ничего не спрашивая.\n\n"
     "Пример: агент «автоотчёт» из двух шагов. Шаг 1 — запрос к модели,\n"
     "шаг 2 — конвертация ответа в документ Word. Вход один — поле «вопрос».\n"
     "Вы пишете вопрос, агент сам передаёт ответ модели на конвертацию\n"
     "и выдаёт готовый файл."),
    ("Как собрать своего агента",
     "1. Нажмите «Собрать агента» в шапке панели.\n"
     "2. Дайте агенту имя и опишите словами, что он делает.\n"
     "3. Перенесите инструменты в шаги (двойной клик по инструменту слева).\n"
     "   Стрелками меняйте порядок шагов.\n"
     "4. Свяжите поля шагов: выберите в выпадающем списке привязку.\n"
     "   $вход.имя — сюда придёт то, что пользователь ввёл в поле входа.\n"
     "   $шаг1.поле — сюда придёт поле из результата первого шага.\n"
     "   Что писать в поле входа, подсказывает инструмент, к которому ведёт привязка:\n"
     "   путь к файлу, текст или адрес.\n"
     "5. Добавьте поля во «Вход агента»: имя поля и подсказка к нему.\n"
     "   Если вы сослались на поле входа, не добавив его, сборщик добавит сам.\n"
     "Нажмите «Сохранить агента» — агент появится в списке с пометкой [рецепт]\n"
     "и запустится как обычный инструмент."),
    ("Обычная панель",
     "Слева — список инструментов и агентов, справа — описание, поля ввода и результат.\n"
     "«Копировать результат» кладёт результат (или выделенный фрагмент) в буфер обмена.\n"
     "«Открыть в отдельном окне» открывает инструмент в собственном окне.\n"
     "Кнопка «Собрать агента» в шапке открывает окно сборки агентов —\n"
     "она есть у всех, без всяких паролей."),
    ("Отзывы",
     "Кнопка «Отзывы» в шапке. Выберите тип (чего не хватает / что лучше исправить /\n"
     "ошибка) и напишите текст.\n"
     "«Сохранить в журнал» — отзыв останется только на этом компьютере.\n"
     "«Отправить на GitHub» — откроет страницу Issues проекта с готовым текстом;\n"
     "нажмите там Submit, и отзыв увидят все. Нужен интернет.\n"
     "Ссылку на проект можно сохранить — она запомнится."),
    ("Настройки",
     "Тема — цвет оформления панели и окон.\n"
     "Язык интерфейса — русский / english, меняется всё приложение целиком.\n"
     "Шрифт, размер окна, акцентный цвет и фоновая картинка с затемнением — тоже здесь.\n"
     "«Сбросить всё» — вернуть настройки по умолчанию."),
    ("Фабрика агентов",
     "Публичная версия собирается github_pack.py: из dev_panel.py вырезаются\n"
     "админ-блоки, в public/ попадает panel_user.py и лайт-комплект\n"
     "(panel_user, spec-файл, иконка, settings.json). Файлы у публичной и\n"
     "приватной версии совпадают, кроме админки."),
]

_EN = [
    ("Getting started",
     "1. Run FluxCore.exe (or the panel script: python dev_panel.py).\n"
     "2. On the left - the list of tools and agents. On the right - description and fields.\n"
     "3. Fill the fields and press Run. The result appears below;\n"
     "   Copy result puts it into the clipboard."),
    ("Tools",
     "A tool is a single operation: table analysis, model query, conversion.\n"
     "Each tool has its own input fields: the label next to a field tells you what to enter\n"
     "(for example \"file (path to CSV or Excel)\" - it needs a path).\n"
     "Open in separate window opens the tool in its own window:\n"
     "its size and entered values are remembered.\n"
     "Refresh list re-reads the tools folder - new tools and agents appear by themselves."),
    ("Agents",
     "An agent is several tools chained together, step by step.\n"
     "You enter the data once and get the result of the whole chain.\n\n"
     "Agent input means the fields you will fill in when you run the agent.\n"
     "Each field is one question to the agent: a file path, an email address, a task text.\n"
     "The label next to the field tells you what to write.\n"
     "If there are no input fields, the agent starts right away without asking anything.\n\n"
     "Example: the agent \"autoreport\" with two steps. Step 1 - a model query,\n"
     "step 2 - converting the answer into a Word document. One input - the \"question\" field.\n"
     "You write the question, the agent passes the model answer to the conversion\n"
     "itself and gives you the ready file."),
    ("How to build your own agent",
     "1. Press Build agent in the panel header.\n"
     "2. Give the agent a name and describe what it does.\n"
     "3. Move tools into steps (double-click a tool on the left).\n"
     "   Use the arrows to change the order of steps.\n"
     "4. Link step fields: pick a binding in the drop-down list.\n"
     "   $in.name - the value the user typed into this input field arrives here.\n"
     "   $step1.field - the field from the first step result arrives here.\n"
     "   What to put into an input field is suggested by the tool the binding leads to:\n"
     "   a file path, text or an address.\n"
     "5. Add fields to the agent input: field name and a hint.\n"
     "   If you referenced an input field without adding it, the builder adds it itself.\n"
     "Press Save agent - the agent appears in the list marked [recipe]\n"
     "and runs like a normal tool."),
    ("Main panel",
     "On the left - the list of tools and agents, on the right - description, input fields and result.\n"
     "Copy result puts the result (or a selected fragment) into the clipboard.\n"
     "Open in separate window opens the tool in its own window.\n"
     "The Build agent button in the header opens the agent builder window -\n"
     "it is available to everyone, no passwords needed."),
    ("Feedback",
     "The Feedback button in the header. Pick a type (missing / improvement / bug)\n"
     "and write the text.\n"
     "Save to journal keeps the feedback only on this computer.\n"
     "Send to GitHub opens the project Issues page with the text ready;\n"
     "press Submit there so everyone sees it. Internet required.\n"
     "You can save the project link - it will be remembered."),
    ("Settings",
     "Theme - the color scheme of the panel and windows.\n"
     "Interface language - russian / english, the whole app switches.\n"
     "Font, window size, accent color and background image with dimming are here too.\n"
     "Reset all restores default settings."),
    ("Agent factory",
     "The public version is built by github_pack.py: admin blocks are cut\n"
     "from dev_panel.py, and public/ gets panel_user.py and the lite pack\n"
     "(panel_user, spec file, icon, settings.json). Files are identical\n"
     "between public and private versions, except for the admin panel."),
]

_языки = {"русский": _RU, "english": _EN}


def разделы(язык):
    """Список разделов (заголовок, текст) для выбранного языка."""
    return _языки.get(язык, _RU)


def текст(язык):
    """Полный текст справки одной строкой, с нумерацией разделов."""
    части = []
    номер = 0
    for заголовок, тело in разделы(язык):
        номер += 1
        части.append(str(номер) + ". " + заголовок + "\n" + тело)
    return "\n\n".join(части)


if __name__ == "__main__":
    ошибок = 0
    if "Начало работы" not in текст("русский"):
        print("FAIL 1"); ошибок += 1
    if "Getting started" not in текст("english"):
        print("FAIL 2"); ошибок += 1
    if len(разделы("русский")) != len(разделы("english")):
        print("FAIL 3"); ошибок += 1
    if "Начало работы" not in текст("несуществующий"):
        print("FAIL 4"); ошибок += 1
    if текст("русский").count("1. ") < 1:
        print("FAIL 5"); ошибок += 1
    if len(разделы("русский")) != 8 or len(разделы("english")) != 8:
        print("FAIL 6"); ошибок += 1
    if "Вход агента" not in текст("русский") or "Agent input" not in текст("english"):
        print("FAIL 7"); ошибок += 1
    if "$вход.имя" not in текст("русский") or "$step1.field" not in текст("english"):
        print("FAIL 8"); ошибок += 1
    if "Собрать агента" not in текст("русский") or "Build agent" not in текст("english"):
        print("FAIL 9"); ошибок += 1
    print("справка: FAIL" if ошибок else "справка: 9 из 9 ok")
