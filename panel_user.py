# -*- coding: utf-8 -*-
"""
FluxCore — пользовательская панель управления.

Запуск:    python panel_user.py
Панель: список инструментов и рецептов, ручной запуск с полями входа
и результатом, справка по инструменту.
"""

import os
import sys
import json
import re
import tempfile
import traceback

БАЗА = os.path.dirname(os.path.abspath(__file__))
if БАЗА not in sys.path:
    sys.path.insert(0, БАЗА)

import tools_core

try:
    import openpyxl
except ImportError:
    openpyxl = None
try:
    import docx
except ImportError:
    docx = None

try:
    import tool_windows
except ImportError:
    tool_windows = None

try:
    import language_core
except ImportError:
    language_core = None

try:
    import recipe_builder
except ImportError:
    recipe_builder = None


def тр(строка):
    if language_core:
        return language_core.тр(строка)
    return строка


def языковой_опис(опис):
    funkciya = getattr(language_core, "языковой_опис", None) if language_core else None
    if callable(funkciya):
        return funkciya(опис)
    return опис


ИКОНКА = os.path.join(БАЗА, "FluxCore.ico")
if getattr(sys, "frozen", False) and os.environ.get("APPDATA"):
    _ДАННЫЕ = os.path.join(os.environ["APPDATA"], "FluxCore")
    os.makedirs(_ДАННЫЕ, exist_ok=True)
    _СТАРЫЕ = os.path.join(БАЗА, "settings.json")
    SETTINGS_PATH = os.path.join(_ДАННЫЕ, "settings.json")
    if os.path.exists(_СТАРЫЕ) and not os.path.exists(SETTINGS_PATH):
        try:
            import shutil
            shutil.move(_СТАРЫЕ, SETTINGS_PATH)
        except OSError:
            pass
else:
    SETTINGS_PATH = os.path.join(БАЗА, "settings.json")
ВЕРСИЯ = "1.4.0"

try:
    import tkinter as tk
    from tkinter import messagebox, scrolledtext, filedialog, colorchooser
    from tkinter import font as tkfont
    _ЕСТЬ_TK = True
except ImportError:
    _ЕСТЬ_TK = False

try:
    from PIL import Image, ImageEnhance
    _ЕСТЬ_PIL = True
except ImportError:
    _ЕСТЬ_PIL = False

if _ЕСТЬ_TK:
    _настоящий_messagebox = messagebox

    class _ПереводчикДиалогов:
        def __getattr__(self, имя):
            функция = getattr(_настоящий_messagebox, имя)
            def обёртка(*аргументы, **именованные):
                аргументы = [тр(а) if isinstance(а, str) else а for а in аргументы]
                return функция(*аргументы, **именованные)
            return обёртка

    messagebox = _ПереводчикДиалогов()


def _выделено(виджет):
    if not _ЕСТЬ_TK:
        return None
    try:
        if hasattr(виджет, "tag_ranges"):
            if not виджет.tag_ranges("sel"):
                return None
        elif not виджет.selection_present():
            return None
        текст = виджет.get("sel.first", "sel.last")
    except Exception:
        return None
    return текст or None


def _копировать(виджет):
    if not _ЕСТЬ_TK:
        return ""
    текст = _выделено(виджет)
    if текст is None:
        if hasattr(виджет, "tag_ranges"):
            текст = виджет.get("1.0", "end-1c")
        else:
            текст = виджет.get()
    if not текст:
        return ""
    виджет.clipboard_clear()
    виджет.clipboard_append(текст)
    return текст


def _вставить(виджет):
    if not _ЕСТЬ_TK:
        return ""
    try:
        текст = виджет.clipboard_get()
    except Exception:
        return ""
    if not текст:
        return ""
    if _выделено(виджет) is not None:
        виджет.delete("sel.first", "sel.last")
    виджет.insert("insert", текст)
    return текст


def _справка_по_инструменту(имя, опис):
    имя = str(имя or "инструмент")
    if not isinstance(опис, dict):
        опис = {}
    готовая = str(опис.get("инструкция") or "").strip()
    if готовая:
        return тр("ИНСТРУКЦИЯ: %s\n\n%s") % (имя, готовая)
    строки = [тр("ИНСТРУКЦИЯ: %s") % имя, ""]
    _ф_поля = getattr(language_core, "имя_поля", None) if language_core else None
    делает = str(опис.get("что_делает") or опис.get("описание") or "").strip()
    строки.append(тр("Что делает:"))
    строки.append("  " + (делает or тр("уточните в описании инструмента")))
    строки.append("")
    вход = опис.get("вход") if isinstance(опис.get("вход"), dict) else {}
    строки.append(тр("Поля ввода:"))
    if вход:
        for поле, подсказка in вход.items():
            имя_вид = _ф_поля(поле) if callable(_ф_поля) else поле
            строки.append("  • %s — %s" % (имя_вид, str(подсказка or "").strip()))
    else:
        строки.append(тр("  (полей ввода нет — просто нажмите «Запустить»)"))
    строки.append("")
    выход = опис.get("выход") if isinstance(опис.get("выход"), dict) else {}
    if выход:
        строки.append(тр("Что вернёт:"))
        for ключ, смысл in выход.items():
            имя_вид = _ф_поля(ключ) if callable(_ф_поля) else ключ
            строки.append("  • %s — %s" % (имя_вид, str(смысл or "").strip()))
        строки.append("")
    строки.append(тр("Как пользоваться:"))
    строки.append(тр("  1. Заполните поля по подсказкам выше."))
    строки.append(тр("  2. Нажмите «Запустить» — результат появится в поле ниже."))
    строки.append(тр("  3. «Копировать результат» кладёт его в буфер обмена."))
    строки.append(тр("  4. Если случится ошибка, она появится в том же поле."))
    return "\n".join(строки)


ТЕМЫ = {
    "тёмная": {"фон": "#232323", "панель": "#2b2b2b", "поле": "#1e1e1e", "текст": "#e8e8e8", "приглушённый": "#9a9a9a", "акцент": "#b03a3a"},
    "светлая": {"фон": "#f2f0eb", "панель": "#ffffff", "поле": "#fafafa", "текст": "#26262a", "приглушённый": "#6f6f76", "акцент": "#b03a3a"},
    "серая": {"фон": "#3a3f44", "панель": "#454b51", "поле": "#30363b", "текст": "#dcdfe2", "приглушённый": "#9aa0a6", "акцент": "#4a90d9"},
    "неон": {"фон": "#0e0e16", "панель": "#171724", "поле": "#0a0a12", "текст": "#eaeaff", "приглушённый": "#8f8fc0", "акцент": "#39ff14"},
    "космос": {"фон": "#0b1026", "панель": "#141a33", "поле": "#0d1230", "текст": "#e6ecff", "приглушённый": "#8fa0d0", "акцент": "#ff6ec7"},
}
ИМЕНА_ТЕМ = ["тёмная", "светлая", "серая", "неон", "космос"]
УМОЛЧАНИЯ = {"тема": "тёмная", "шрифт": 10, "окно": "1000x680", "акцент": "", "фон": "", "затемнение_фона": 45, "язык": "русский"}


def цвета(настройки):
    пал = dict(ТЕМЫ.get(настройки.get("тема"), ТЕМЫ["тёмная"]))
    if настройки.get("акцент"):
        пал["акцент"] = настройки["акцент"]
    return пал


def проверить_настройки(данные):
    ошибки = []
    испр = dict(УМОЛЧАНИЯ)
    if not isinstance(данные, dict):
        return False, испр, ["настройки не словарь"]
    if "тема" in данные:
        тема = данные["тема"]
        if тема not in ТЕМЫ: тема = УМОЛЧАНИЯ["тема"]
        испр["тема"] = тема
    if "шрифт" in данные:
        try:
            шрифт = int(данные["шрифт"])
        except (TypeError, ValueError):
            шрифт = 10
        if шрифт < 8: шрифт = 8
        if шрифт > 18: шрифт = 18
        испр["шрифт"] = шрифт
    if "окно" in данные:
        окно = str(данные["окно"] or "")
        if not re.fullmatch(r"\d{3,5}x\d{3,5}", окно): окно = УМОЛЧАНИЯ["окно"]
        испр["окно"] = окно
    if "акцент" in данные:
        акцент = str(данные["акцент"] or "")
        if акцент and not re.fullmatch(r"#[0-9a-fA-F]{6}", акцент): акцент = ""
        испр["акцент"] = акцент
    if "фон" in данные:
        фон = str(данные["фон"] or "")
        if фон and not os.path.exists(фон): фон = ""
        испр["фон"] = фон
    if "затемнение_фона" in данные:
        try:
            затемнение = int(данные["затемнение_фона"])
        except (TypeError, ValueError):
            затемнение = 45
        if затемнение < 0: затемнение = 0
        if затемнение > 90: затемнение = 90
        испр["затемнение_фона"] = затемнение
    if "язык" in данные:
        яз = str(данные["язык"] or "")
        if яз not in ("русский", "english", "английский", "испанский"): яз = "русский"
        испр["язык"] = яз
    return (not ошибки), испр, ошибки


def прочитать_настройки(путь=None):
    путь = путь or SETTINGS_PATH
    данные = dict(УМОЛЧАНИЯ)
    try:
        with open(путь, encoding="utf-8") as поток:
            сохранённые = json.load(поток)
        if isinstance(сохранённые, dict): данные.update(сохранённые)
    except (OSError, ValueError): pass
    _, испр, _ = проверить_настройки(данные)
    return испр


def сохранить_настройки(настройки, путь=None):
    путь = путь or SETTINGS_PATH
    ок, испр, ошибки = проверить_настройки(настройки)
    if not ок: return False, "; ".join(ошибки)
    try:
        with open(путь, "w", encoding="utf-8") as поток:
            json.dump(испр, поток, ensure_ascii=False, indent=2)
    except OSError as ошибка:
        return False, тр("не удалось записать файл: %s") % ошибка
    return True, испр


_BG_CACHE = {}


def подготовить_фон(настройки):
    источник = настройки.get("фон", "")
    if not источник or not _ЕСТЬ_PIL or not os.path.exists(источник): return None
    ключ = (источник, настройки.get("затемнение_фона", 45))
    if ключ in _BG_CACHE and os.path.exists(_BG_CACHE[ключ]): return _BG_CACHE[ключ]
    try:
        изображение = Image.open(источник).convert("RGB")
        изображение.thumbnail((1600, 1000))
        доля = 1.0 - настройки.get("затемнение_фона", 45) / 100.0
        изображение = ImageEnhance.Brightness(изображение).enhance(доля)
        выход = os.path.join(tempfile.gettempdir(), "fluxcore_bg.png")
        изображение.save(выход, "PNG")
        _BG_CACHE[ключ] = выход
        return выход
    except Exception: return None


def поля_для(описание):
    return list((описание or {}).get("вход", {}).keys())


def _JSON(данные):
    return json.dumps(данные, ensure_ascii=False, indent=2)


def _поставить_иконку(окно):
    try:
        if os.path.exists(ИКОНКА): окно.iconbitmap(ИКОНКА)
    except Exception: pass


class Панель:
    def __init__(self, корень):
        self.корень = корень
        self.настройки = прочитать_настройки()
        self.цвета = цвета(self.настройки)
        if language_core:
            language_core.установить(language_core.допустимый(self.настройки.get("язык", "русский")))
        корень.title("FluxCore %s" % ВЕРСИЯ)
        _поставить_иконку(корень)
        корень.geometry(self.настройки["окно"])
        корень.configure(bg=self.цвета["фон"])
        self._настроить_шрифт()
        self.рамка = tk.Frame(корень, bg=self.цвета["фон"])
        self.рамка.pack(fill="both", expand=True)
        self.текущее = None
        self.экран = "обычная"
        self._фото_фона = None
        self._канвас = None
        self.окна = tool_windows.Менеджер(self) if tool_windows else None
        self.показать_обычную()

    def _настроить_шрифт(self):
        try:
            базовый = tkfont.nametofont("TkDefaultFont")
            базовый.configure(size=self.настройки["шрифт"])
            мономер = tkfont.nametofont("TkFixedFont")
            мономер.configure(size=self.настройки["шрифт"])
        except Exception:
            pass

    def _очистить(self):
        for виджет in self.рамка.winfo_children(): виджет.destroy()
        self._фото_фона = None
        self._канвас = None

    def _подложка(self):
        путь = подготовить_фон(self.настройки)
        if not путь: return None
        try:
            self._фото_фона = tk.PhotoImage(file=путь)
            self._канвас = tk.Canvas(self.рамка, highlightthickness=0, bd=0, bg=self.цвета["фон"])
            self._канвас.place(x=0, y=0, relwidth=1, relheight=1)
            self._канвас.create_image(0, 0, image=self._фото_фона, anchor="nw")
            return self._канвас
        except Exception:
            self._фото_фона = None
            self._канвас = None
            return None

    def _кнопка(self, родитель, text, команда):
        текст = тр(text)
        btn = tk.Button(родитель, text=текст, command=команда, bg=self.цвета["панель"], fg=self.цвета["текст"],
                        activebackground=self.цвета["акцент"], activeforeground="#ffffff", relief="groove")
        btn._исходный_текст = text
        return btn

    def _ярлык(self, родитель, text, цвет=None, **кв):
        текст = тр(text)
        кв.setdefault("bg", self.цвета["панель"])
        кв.setdefault("fg", цвет or self.цвета["текст"])
        return tk.Label(родитель, text=текст, **кв)

    def _кнопки_буфера(self, виджет):
        if not _ЕСТЬ_TK or виджет is None: return None
        сетка = виджет.grid_info()
        try:
            упак = виджет.pack_info()
        except tk.TclError:
            упак = None
        рам = tk.Frame(виджет.master, bg=self.цвета["панель"])
        if сетка:
            столбец = сетка["column"] + (сетка.get("columnspan") or 1)
            рам.grid(row=сетка["row"], column=столбец, sticky="w", pady=сетка.get("pady") or 0)
        elif упак:
            если_текст = hasattr(виджет, "tag_ranges")
            if если_текст:
                рам.pack(side="bottom", fill="x", pady=(2, 0))
            else:
                рам.pack(side="left", padx=(4, 0))
        else:
            return None
        self._кнопка(рам, "Копировать", lambda: _копировать(виджет)).pack(side="left")
        self._кнопка(рам, "Вставить", lambda: _вставить(виджет)).pack(side="left", padx=(4, 0))
        return рам

    def показать_обычную(self):
        self.экран = "обычная"
        self._очистить()
        канвас = self._подложка()

        if канвас:
            self.корень.bind("<Configure>", self._перерисовать_с_фото)
            self._нарисовать_с_фото()
        else:
            верх = tk.Frame(self.рамка, bg=self.цвета["панель"])
            верх.pack(fill="x", padx=10, pady=(8, 4))
            self._ярлык(верх, "FluxCore %s" % ВЕРСИЯ, font=("Segoe UI", 16, "bold")).pack(side="left")
            self._кнопка(верх, "Отзывы", self.показать_отзывы).pack(side="right", padx=6)
            self._кнопка(верх, "Инструкция", self.показать_инструкцию).pack(side="right", padx=6)
            self._кнопка(верх, "Обновить список", self.обновить_список).pack(side="right", padx=6)
            self._кнопка(верх, "Настройки", self.показать_настройки).pack(side="right", padx=6)
            if recipe_builder:
                self._кнопка(верх, тр("Собрать агента"), lambda: recipe_builder.открыть(self, self.цвета)).pack(
                    side="right", padx=6)

            тело = tk.Frame(self.рамка, bg=self.цвета["фон"])
            тело.pack(fill="both", expand=True, padx=10, pady=(0, 10))
            лево = tk.Frame(тело, bg=self.цвета["фон"])
            лево.pack(side="left", fill="y", padx=(0, 4))
            self._ярлык(лево, "Инструменты", bg=self.цвета["фон"]).pack(anchor="w")
            self.список = tk.Listbox(лево, width=30, exportselection=False, bg=self.цвета["поле"],
                                     fg=self.цвета["текст"], selectbackground=self.цвета["акцент"],
                                     selectforeground="#ffffff")
            self.список.pack(fill="both", expand=True)
            self.список.bind("<<ListboxSelect>>", self.выбран)

            self.право = tk.Frame(тело, bg=self.цвета["фон"])
            self.право.pack(side="left", fill="both", expand=True, padx=(4, 0))
            self.обновить_список()

    def _нарисовать_с_фото(self):
        for виджет in self.рамка.winfo_children():
            if виджет != self._канвас: виджет.destroy()
        верх = tk.Frame(self._канвас, bg=self.цвета["панель"])
        self._ярлык(верх, "FluxCore %s" % ВЕРСИЯ, font=("Segoe UI", 16, "bold")).pack(side="left", padx=8)
        self._кнопка(верх, "Отзывы", self.показать_отзывы).pack(side="right", padx=6)
        self._кнопка(верх, "Инструкция", self.показать_инструкцию).pack(side="right", padx=6)
        self._кнопка(верх, "Обновить список", self.обновить_список).pack(side="right", padx=6)
        self._кнопка(верх, "Настройки", self.показать_настройки).pack(side="right", padx=6)
        if recipe_builder:
            self._кнопка(верх, "Собрать агента", lambda: recipe_builder.открыть(self, self.цвета)).pack(side="right",
                                                                                                        padx=6)

        self._элементы_канваса = getattr(self, "_элементы_канваса", {})
        self._элементы_канваса["верх"] = self._канвас.create_window(0, 0, window=верх, anchor="nw", width=1000,
                                                                    height=48)

        self._ярлык(self._канвас, "Инструменты", bg=self.цвета["фон"], fg=self.цвета["текст"]).place(x=8, y=52)
        self.список = tk.Listbox(self._канвас, width=30, exportselection=False, bg=self.цвета["поле"],
                                 fg=self.цвета["текст"], selectbackground=self.цвета["акцент"],
                                 selectforeground="#ffffff")
        self.список.place(x=8, y=72, width=250, height=self.корень.winfo_height() - 100)
        self.список.bind("<<ListboxSelect>>", self.выбран)

        self.право = tk.Frame(self._канвас, bg=self.цвета["фон"])
        self.право.place(x=270, y=52, relwidth=1, relheight=1, width=-286, height=-68)
        self.обновить_список()
        self.корень.bind("<Configure>", self._перерисовать_с_фото)

    def _перерисовать_с_фото(self, событие=None):
        if self.экран == "обычная" and self._канвас:
            ширина = self._канвас.winfo_width()
            высота = self._канвас.winfo_height()
            if ширина < 10 or высота < 10: return
            if hasattr(self, "_элементы_канваса") and "верх" in self._элементы_канваса:
                self._канвас.itemconfigure(self._элементы_канваса["верх"], width=ширина)
            if hasattr(self, "список"): self.список.place_configure(height=высота - 100)
            if hasattr(self, "право"): self.право.place_configure(width=ширина - 286, height=высота - 68)

    def обновить_список(self):
        try:
            self.реестр = tools_core.реестр()
        except BaseException as ошибка:
            messagebox.showerror("FluxCore", тр("Не удалось прочитать папку tools: %s") % ошибка)
            self.реестр = {}
        self.имена = sorted(к for к, з in self.реестр.items() if з["тип"] != "ошибка" and not tools_core.служебный(з))
        self.ошибки = sorted(к for к, з in self.реестр.items() if з["тип"] == "ошибка" and not tools_core.служебный(з))
        self.список.delete(0, "end")

        for имя in self.имена:
            пометка = " [рецепт]" if self.реестр[имя]["тип"] == "рецепт" else ""

            # Умная нормализация: если имя системное английское, приводим его к русскому ключу
            базовый_ключ = имя
            if имя == "quote_generator":
                базовый_ключ = "генератор_кп"
            elif имя == "model_query":
                базовый_ключ = "запрос_к_модели"
            elif имя == "lead_parser":
                базовый_ключ = "парсер_лидов"
            elif имя == "action_log":
                базовый_ключ = "журнал_действий"

            # Теперь прогоняем чистый русский ключ через i18n движок
            if language_core and hasattr(language_core, "имя_инструмента"):
                показ = language_core.имя_инструмента(базовый_ключ)
            else:
                _ф_имя = getattr(language_core, "имя_инструмента", None)
                показ = _ф_имя(базовый_ключ) if callable(_ф_имя) else базовый_ключ

            self.список.insert("end", str(показ) + пометка)

        for файл in self.ошибки: self.список.insert("end", файл + " [ошибка]")
        if self.текущее in self.имена:
            индекс = self.имена.index(self.текущее)
            self.список.selection_clear(0, "end")
            self.список.selection_set(индекс)
        else:
            self.текущее = None
        self.нарисовать_право()

    def выбран(self, событие=None):
        выделено = self.список.curselection()
        if not выделено: return
        строка = self.список.get(выделено)

        # Отрезаем системные пометки статуса
        ключ = строка.replace(" [рецепт]", "").replace(" [ошибка]", "").strip()

        # 🚀 СУПЕР-ФИКС ДЛЯ АГЕНТА: Если это имя нашего главного рецепта на любом языке
        if ключ.lower() in ("ai agent softline v1", "agente ia softline v1", "ии агент softline v1",
                            "ии_агент_softline_v1"):
            ключ = "ИИ_Агент_Softline_v1"

        # Декодируем остальные красивые имена обратно в технические ключи реестра
        elif language_core and hasattr(language_core, "инструмент_настоящее_имя"):
            истинное_имя = language_core.инструмент_настоящее_имя(ключ)

            # Привязка для базовых инструментов хакатона
            if истинное_имя.lower() == "генератор_кп":
                истинное_имя = "quote_generator"
            elif истинное_имя.lower() == "запрос_к_модели":
                истинное_имя = "model_query"
            elif истинное_имя.lower() == "парсер_лидов":
                истинное_имя = "lead_parser"
            elif истинное_имя.lower() == "журнал_действий":
                истинное_имя = "action_log"

            # Восстанавливаем технические змейки (_) для обычных инструментов конвейера
            if истинное_имя not in self.реестр:
                для_поиска = истинное_имя.lower().replace(" ", "_")
                if для_поиска in self.реестр:
                    истинное_имя = для_поиска

            ключ = истинное_имя

        if ключ not in self.реестр:
            _ф_наст = getattr(language_core, "инструмент_настоящее_имя", None)
            if callable(_ф_наст): ключ = _ф_наст(ключ)

        if ключ == self.текущее:
            self.текущее = None
            self.список.selection_clear(0, "end")
            self.нарисовать_право()
            return

        self.текущее = ключ if ключ in self.реестр else None
        self.нарисовать_право()

    def нарисовать_право(self):
        for виджет in self.право.winfo_children(): виджет.destroy()
        self.входы = {}
        ц = self.цвета
        if not self.имена and not self.ошибки:
            self._ярлык(self.право,
                        тр("Инструментов пока нет.\n\nПоложи .py-файлы инструментов в папку tools\nрядом с исполняемым файлом."),
                        fg=ц["приглушённый"], justify="left", bg=ц["фон"]).pack(anchor="nw", pady=24)
            return
        запись = self.реестр.get(self.текущее) if self.текущее else None
        if запись is None:
            self._ярлык(self.право, тр("— выбери инструмент слева —"), fg=ц["приглушённый"], bg=ц["фон"]).pack(
                anchor="nw", pady=12)
            return

        if запись["тип"] == "ошибка":
            self._ярлык(self.право, тр("Файл повреждён"), font=("Segoe UI", 12, "bold"), fg="#c0392b",
                        bg=ц["фон"]).pack(anchor="nw")
            self._ярлык(self.право, запись.get("причина", ""), justify="left", wraplength=640, bg=ц["фон"]).pack(
                anchor="nw", pady=6)
            return

        опис = языковой_опис(запись["описание"])
        self.сам_опис = опис
        _ф_имя = getattr(language_core, "имя_инструмента", None)
        показ_имя = _ф_имя(опис.get("имя", self.текущее)) if callable(_ф_имя) else опис.get("имя", self.текущее)
        self._ярлык(self.право, показ_имя, font=("Segoe UI", 12, "bold"), anchor="w", bg=ц["фон"]).pack(fill="x")
        self._ярлык(self.право, опис.get("что_делает", ""), justify="left", wraplength=660, anchor="w",
                    bg=ц["фон"]).pack(fill="x", pady=(0, 8))
        if запись["тип"] == "рецепт":
            шаги = запись["данные"].get("шаги", [])
            _ф_имя = getattr(language_core, "имя_инструмента", None)
            текст_шагов = "\n".join(
                "%d. %s" % (н, _ф_имя(шаг.get("инструмент", "?")) if callable(_ф_имя) else шаг.get("инструмент", "?"))
                for н, шаг in enumerate(шаги, 1))
            self._ярлык(self.право, "Шаги рецепта:\n" + текст_шагов, justify="left", anchor="w", fg=ц["приглушённый"],
                        bg=ц["фон"]).pack(fill="x", pady=(0, 8))
        поля = поля_для(опис)
        if поля:
            сетка = tk.Frame(self.право, bg=ц["фон"])
            сетка.pack(fill="x", pady=4)
            for н, ключ in enumerate(поля):
                # 🚀 Переводим подсказку поля на лету
                подсказка_сырая = str(опис["вход"].get(ключ, ""))[:44]
                подсказка = тр(подсказка_сырая)

                # 🚀 Переводим само название поля ввода (например, "организация" -> "organization")
                if language_core and hasattr(language_core, "имя_поля"):
                    имя_вид = language_core.имя_поля(ключ)
                else:
                    _ф_поля = getattr(language_core, "имя_поля", None)
                    имя_вид = _ф_поля(ключ) if callable(_ф_поля) else ключ

                self._ярлык(сетка, "%s (%s):" % (имя_вид, подсказка), bg=ц["фон"]).grid(row=н, column=0, sticky="w",
                                                                                        pady=2)
                поле = tk.Entry(сетка, width=48, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
                поле.grid(row=н, column=1, sticky="we", pady=2, padx=(6, 0))
                self.входы[ключ] = поле
                self._кнопки_буфера(поле)
            сетка.columnconfigure(1, weight=1)
        строка_кнопок = tk.Frame(self.право, bg=ц["фон"])
        строка_кнопок.pack(anchor="w", pady=8)
        self._кнопка(строка_кнопок, "Запустить", self.запустить).pack(side="left")
        self._кнопка(строка_кнопок, "Справка", self.справка).pack(side="left", padx=(6, 0))
        if tool_windows:
            self._кнопка(строка_кнопок, "Открыть в отдельном окне", self.открыть_окно).pack(side="left", padx=(6, 0))

        self._ярлык(self.право, "Результат", anchor="w", bg=ц["фон"]).pack(fill="x")
        рамка_текста = tk.Frame(self.право, bg=ц["фон"])
        рамка_текста.pack(fill="both", expand=True)

        self.результат = tk.Text(рамка_текста, height=12, wrap="word", bg=ц["поле"], fg=ц["текст"],
                                 insertbackground=ц["текст"], relief="flat")
        self.результат.pack(side="left", fill="both", expand=True)
        скролл = tk.Scrollbar(рамка_текста, command=self.результат.yview, bg=ц["панель"], activebackground=ц["акцент"],
                              troughcolor=ц["фон"], width=12, relief="flat", bd=0)
        скролл.pack(side="right", fill="y")
        self.результат.config(yscrollcommand=скролл.set)
        self._кнопки_буфера(self.результат)

    def запустить(self):
        if not self.текущее: return
        словарь = {ключ: поле.get() for ключ, поле in self.входы.items()}
        try:
            вывод = tools_core.запустить(self.текущее, словарь, реестр_=self.реестр)
            if isinstance(вывод, dict):
                блоки = []
                if "ответ" in вывод:
                    отв = вывод["ответ"]
                    if isinstance(отв, dict) and "текст_ответа" in отв:
                        блоки.append(f"💬 ОТВЕТ КЛИЕНТУ:\n{отв['текст_ответа']}")
                    else:
                        блоки.append(f"💬 ОТВЕТ КЛИЕНТУ:\n{отв}")
                if "кп" in вывод:
                    чистый_бланк = str(вывод['кп']).replace('\\n', '\n')
                    блоки.append(f"\n📄 СФОРМИРОВАННЫЙ ДОКУМЕНТ:\n{чистый_бланк}")
                текст = "\n========================================\n".join(блоки) if блоки else _JSON(вывод)
            else:
                текст = str(вывод)
        except BaseException:
            текст = тр("ОШИБКА:\n") + traceback.format_exc()
        self.результат.insert("end", "\n" + текст + "\n")
        self.результат.see("end")

    def справка(self):
        if not self.текущее: return
        текст = _справка_по_инструменту(self.текущее, getattr(self, "сам_опис", None))
        self.результат.delete("1.0", "end")
        self.результат.insert("1.0", текст)

    def открыть_окно(self):
        if not (tool_windows and self.текущее and self.текущее in self.реестр): return
        try:
            self.окна.открыть(self.текущее, self.реестр[self.текущее], self.цвета)
        except BaseException as ошибка:
            messagebox.showerror("FluxCore", тр("Не удалось открыть окно: %s") % ошибка)

    def показать_отзывы(self):
        try:
            import otzyvy_core
        except ImportError:
            otzyvy_core = None
        self.экран = "отзывы"
        self._очистить()
        self._подложка()
        рам = tk.Frame(self.рамка, bg=self.цвета["фон"])
        рам.pack(fill="both", expand=True, padx=16, pady=10)
        self._ярлык(рам, "Отзывы", font=("Segoe UI", 14, "bold"), bg=self.цвета["фон"]).pack(anchor="w")
        строка_типа = tk.Frame(рам, bg=self.цвета["фон"])
        строка_типа.pack(fill="x", pady=3)
        если_типы = getattr(otzyvy_core, "типы", ["Ошибка"]) if otzyvy_core else ["Ошибка"]
        варианты_типа = tk.StringVar(value=если_типы)
        tk.OptionMenu(строка_типа, варианты_типа, *если_типы).pack(side="left")
        self._ярлык(строка_типа, "Тип отзыва:", anchor="w", bg=self.цвета["фон"]).pack(side="left", padx=(0, 6))
        строка_ссылки = tk.Frame(рам, bg=self.цвета["фон"])
        строка_ссылки.pack(fill="x", pady=3)
        сохранённая = otzyvy_core.прочитать_ссылку() if otzyvy_core else ""
        поле_ссылки = tk.Entry(строка_ссылки, width=48, bg=self.цвета["поле"], fg=self.цвета["текст"],
                               insertbackground=self.цвета["текст"])
        поле_ссылки.insert(0, сохранённая)
        поле_ссылки.pack(side="left")
        self._кнопки_буфера(поле_ссылки)
        self._ярлык(строка_ссылки, "Ссылка на репозиторий:", anchor="w", bg=self.цвета["фон"]).pack(side="left",
                                                                                                    padx=(0, 6))
        текст = scrolledtext.ScrolledText(рам, height=8, bg=self.цвета["поле"], fg=self.цвета["текст"],
                                          insertbackground=self.цвета["текст"])
        текст.pack(fill="x", pady=4)
        self._кнопки_буфера(текст)
        строка_кнопок = tk.Frame(рам, bg=self.цвета["фон"])
        строка_кнопок.pack(anchor="w", pady=4)

        def в_журнал():
            if not otzyvy_core: return
            try:
                журнал = otzyvy_core.добавить(варианты_типа.get(), текст.get("1.0", "end"))
            except ValueError as ошибка:
                messagebox.showinfo("Отзывы", тр(str(ошибка)))
                return
            messagebox.showinfo("Отзывы", тр("Отзыв сохранён в журнал (%d шт.)") % len(журнал))

        def на_gitхаб():
            if not otzyvy_core: return
            try:
                otzyvy_core.открыть_заявку(поле_ссылки.get(), варианты_типа.get(), текст.get("1.0", "end"))
            except ValueError as ошибка:
                messagebox.showinfo("Отзывы", тр(str(ошибка)))
                return
            except OSError as ошибка:
                messagebox.showerror("Отзывы", тр("Ошибка сети: %s") % ошибка)
                return
            messagebox.showinfo("Отзывы", тр("Отзыв открыт на GitHub. Не забудьте нажать Submit"))

        def сохранить_ссылку():
            if not otzyvy_core: return
            try:
                otzyvy_core.сохранить_ссылку(поле_ссылки.get())
            except ValueError as ошибка:
                messagebox.showinfo("Отзывы", тр(str(ошибка)))
                return
            messagebox.showinfo("Отзывы", тр("Ссылка сохранена"))

        self._кнопка(строка_кнопок, "Сохранить в журнал", в_журнал).pack(side="left")
        self._кнопка(строка_кнопок, "Отправить на GitHub", на_gitхаб).pack(side="left", padx=6)
        self._кнопка(строка_кнопок, "Сохранить ссылку", сохранить_ссылку).pack(side="left", padx=6)
        self._кнопка(строка_кнопок, "← Обычная панель", self.показать_обычную).pack(side="left", padx=6)

    def показать_инструкцию(self):
        try:
            import instrukciya
            текст_справки = instrukciya.текст(language_core.язык if language_core else "русский")
        except ImportError:
            текст_справки = "Файл instrukciya.py не найден."
        self.экран = "справка"
        self._очистить()
        self._подложка()
        рам = tk.Frame(self.рамка, bg=self.цвета["фон"])
        рам.pack(fill="both", expand=True, padx=16, pady=10)
        self._ярлык(рам, "Инструкция FluxCore", font=("Segoe UI", 14, "bold"), bg=self.цвета["фон"]).pack(anchor="w")
        поле = scrolledtext.ScrolledText(рам, bg=self.цвета["поле"], fg=self.цвета["текст"],
                                         insertbackground=self.цвета["текст"], wrap="word")
        поле.pack(fill="both", expand=True, pady=4)
        поле.insert("1.0", текст_справки)
        поле.configure(state="disabled")
        кнопки = tk.Frame(рам, bg=self.цвета["фон"])
        кнопки.pack(fill="x")
        self._кнопка(кнопки, "← Обычная панель", self.показать_обычную).pack(side="left")

    def показать_настройки(self):
        ц = self.цвета
        окно = tk.Toplevel(self.корень)
        окно.title(тр("Настройки FluxCore"))
        окно.configure(bg=ц["фон"])
        окно.transient(self.корень)
        окно.grab_set()

        def строка_поля(подпись):
            подпись = тр(подпись)
            рам = tk.Frame(окно, bg=ц["фон"])
            рам.pack(fill="x", padx=14, pady=3)
            tk.Label(рам, text=подпись, width=22, anchor="w", bg=ц["фон"], fg=ц["текст"]).pack(side="left")
            return рам

        # 1. Отрисовка Темы
        рам_тема = строка_поля("Тема:")
        если_яз = language_core
        варианты = tk.StringVar(
            value=если_яз.видимое_имя_темы(self.настройки["тема"]) if если_яз else self.настройки["тема"])
        список_тем = tk.OptionMenu(рам_тема, варианты, *(если_яз.видимые_темы(ИМЕНА_ТЕМ) if если_яз else ИМЕНА_ТЕМ))
        список_тем.configure(bg=ц["поле"], fg=ц["текст"], activebackground=ц["акцент"], activeforeground="#ffffff")
        список_тем.pack(side="left")

        # 2. Отрисовка Языка
        рам_язык = строка_поля("Язык интерфейса:")
        технические_языки = language_core.visible_languages() if language_core else ["русский", "английский"]
        очищенные_тех_языки = [str(яз).lower().strip() for яз in технические_языки]

        текущий_базовый_яз = str(self.настройки.get("язык", "русский")).lower().strip()
        поле_язык = tk.StringVar(value=тр(текущий_базовый_яз))

        self._карта_языков = {тр(яз): яз for яз in очищенные_тех_языки}

        список_языков = tk.OptionMenu(рам_язык, поле_язык, *list(self._карта_языков.keys()))
        список_языков.configure(bg=ц["поле"], fg=ц["текст"], activebackground=ц["акцент"], activeforeground="#ffffff")
        список_языков.pack(side="left")

        # 3. Отрисовка Шрифта
        рам_шрифт = строка_поля("Размер шрифта (8–18):")
        поле_шрифт = tk.Entry(рам_шрифт, width=6, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
        поле_шрифт.insert(0, str(self.настройки["шрифт"]))
        поле_шрифт.pack(side="left")
        self._кнопки_буфера(поле_шрифт)

        # 4. Отрисовка Окна
        рам_окно = строка_поля("Размер окна (ШxВ):")
        поле_окно = tk.Entry(рам_окно, width=12, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
        поле_окно.insert(0, self.настройки["окно"])
        поле_окно.pack(side="left")
        self._кнопки_буфера(поле_окно)

        # 5. Отрисовка Цвета
        текст_акцента = "Accent color:" if (language_core and language_core.язык.lower() == "english") else "Акцентный цвет:"
        рам_акцент = строка_поля(текст_акцента)
        поле_акцент = tk.Entry(рам_акцент, width=10, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
        поле_акцент.insert(0, self.настройки["акцент"] or "")
        поле_акцент.pack(side="left")
        self._кнопки_буфера(поле_акцент)

        def выбрать_цвет():
            цвет = colorchooser.askcolor(parent=окно)
            if цвет and цвет:
                поле_акцент.delete(0, "end")
                поле_акцент.insert(0, цвет.upper())

        self._кнопка(рам_акцент, "Выбрать…", выбрать_цвет).pack(side="left", padx=6)
        self._кнопка(рам_акцент, "Из темы", lambda: поле_акцент.delete(0, "end")).pack(side="left")

        # 6. Отрисовка Фона
        рам_фон = строка_поля("Фоновая картинка:")
        поле_фон = tk.Entry(рам_фон, width=38, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
        поле_фон.insert(0, self.настройки["фон"] or "")
        поле_фон.pack(side="left")
        self._кнопки_буфера(поле_фон)

        def выбрать_фон():
            путь = filedialog.askopenfilename(parent=окно, title=тр("Выбрать картинку фона"),
                                              filetypes=[(тр("Картинки"), "*.png *.jpg *.jpeg *.bmp *.gif"),
                                                         (тр("Все файлы"), "*.*")])
            if путь:
                поле_фон.delete(0, "end")
                поле_фон.insert(0, путь)

        self._кнопка(рам_фон, "Выбрать…", выбрать_фон).pack(side="left", padx=6)
        self._кнопка(рам_фон, "Убрать", lambda: поле_фон.delete(0, "end")).pack(side="left")

        # 7. Отрисовка Затемнения
        рам_затемнение = строка_поля("Затемнение фона (0–90%):")
        поле_затемнение = tk.Entry(рам_затемнение, width=6, bg=ц["поле"], fg=ц["текст"], insertbackground=ц["текст"])
        поле_затемнение.insert(0, str(self.настройки["затемнение_фона"]))
        поле_затемнение.pack(side="left")
        self._кнопки_буфера(поле_затемнение)

        # === ВНУТРЕННИЕ ФУНКЦИИ ЛОГИКИ ===

        def загрузить_языковой_пакет():
            путь = filedialog.askopenfilename(
                parent=окно, title=тр("Выбрать файл локализации"),
                filetypes=[(тр("Файлы локализации"), "*.json"), (тр("Все файлы"), "*.*")])
            if путь:
                успех, результат = language_core.импортировать_язык(путь)
                if успех:
                    тех_имя = str(результат).lower().strip()
                    переведенный_результат = тр(тех_имя)

                    messagebox.showinfo("Локализация",
                                        тр(f"Языковой пакет '{переведенный_результат}' успешно добавлен в систему!"))

                    список_языков['menu'].delete(0, 'end')
                    новые_языки = [str(яз).lower().strip() for яз in language_core.visible_languages()]
                    self._карта_языков = {тр(яз): яз for яз in новые_языки}

                    for показ_имя in self._карта_языков.keys():
                        список_языков['menu'].add_command(label=показ_имя, command=tk._setit(поле_язык, показ_имя))
                    поле_язык.set(переведенный_результат)
                else:
                    messagebox.showerror("Ошибка импорта", тр(результат), parent=окно)

        self._кнопка(рам_язык, "Загрузить язык…", загрузить_языковой_пакет).pack(side="left", padx=6)

        def собрать():
            видимый_выбор = поле_язык.get()
            целевой_язык = self._карта_языков.get(видимый_выбор, "русский")
            return {
                "тема": (language_core.настоящая_тема(варианты.get()) if language_core else варианты.get()),
                "язык": str(целевой_язык).lower().strip(),
                "шрифт": поле_шрифт.get(),
                "окно": поле_окно.get(),
                "акцент": поле_акцент.get().strip(),
                "фон": поле_фон.get().strip(),
                "затемнение_фона": поле_затемнение.get(),
            }

        def сохранить():
            настройки_сборки = собрать()
            ок, ответ = сохранить_настройки(настройки_сборки)
            if not ок:
                messagebox.showerror(тр("Настройки не сохранены"), ответ, parent=окно)
                return
            if language_core:
                language_core.установить(настройки_сборки.get("язык", "русский"))
            if tool_windows:
                try:
                    tool_windows.сбросить_кэш()
                except Exception:
                    pass
            self.настройки = ответ
            self.цвета = цвета(self.настройки)
            self.корень.geometry(self.настройки["окно"])
            self._настроить_шрифт()
            self.корень.configure(bg=self.цвета["фон"])
            if self.окна: self.окна.обновить_тему(self.цвета)
            окно.destroy()
            self.показать_обычную()

        def сбросить():
            ок, ответ = сохранить_настройки(dict(УМОЛЧАНИЯ))
            if not ок:
                messagebox.showerror(тр("Настройки"), ответ, parent=окно)
                return
            if language_core:
                language_core.установить("русский")
            if tool_windows:
                try:
                    tool_windows.сбросить_кэш()
                except Exception:
                    pass
            self.настройки = ответ
            self.цвета = цвета(self.настройки)
            self.корень.geometry(self.настройки["окно"])
            self._настроить_шрифт()
            self.корень.configure(bg=self.цвета["фон"])
            if self.окна: self.окна.обновить_тему(self.цвета)
            окно.destroy()
            self.показать_обычную()

        # Кнопки управления окном
        кнопки = tk.Frame(окно, bg=ц["фон"])
        кнопки.pack(fill="x", padx=14, pady=10)
        b_submit = self._кнопка(кнопки, "Сохранить", сохранить)
        b_submit._исходный_текст = "сохранить"
        b_submit.pack(side="left")
        self._кнопка(кнопки, "Сбросить всё", сбросить).pack(side="left", padx=6)
        self._кнопка(кнопки, "Отмена", окно.destroy).pack(side="left", padx=6)


def main():
    if not _ЕСТЬ_TK:
        print("tkinter недоступен")
        sys.exit(1)
    корень = tk.Tk()
    Панель(корень)
    корень.mainloop()


if __name__ == "__main__":
    main()