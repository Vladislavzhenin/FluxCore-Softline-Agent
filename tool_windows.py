# -*- coding: utf-8 -*-
"""Отдельные окна для инструментов FluxCore. API совместим с панелью:
Менеджер(панель), открыть(имя, запись, цвета), обновить_тему(цвета)."""
import json, os, sys, threading, queue
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import scrolledtext
    _ЕСТЬ_TK = True
except ImportError:
    _ЕСТЬ_TK = False


# --- язык интерфейса: окно инструмента читает язык напрямую ----------------
_ЯЗЫК_КЭШ = {"значение": None}


def _ядро():
    """Модуль language_core или None (без ошибок)."""
    try:
        import language_core as ядро
        return ядро
    except Exception:
        return None


def _язык_английский():
    """True, если в настройках выбран английский. Не зависит от language_core:
    сначала пробует его, затем читает settings-файлы напрямую."""
    if _ЯЗЫК_КЭШ["значение"] is not None:
        return _ЯЗЫК_КЭШ["значение"]
    язык = ""
    _языковое_ядро = _ядро()
    if _языковое_ядро is not None:
        for имя_функции in ("текущий_язык", "прочитать_язык", "получить_язык", "читать_язык"):
            функция = getattr(_языковое_ядро, имя_функции, None)
            if callable(функция):
                try:
                    язык = str(функция() or "")
                except Exception:
                    язык = ""
                break
        if not язык:
            язык = str(getattr(_языковое_ядро, "ТЕКУЩИЙ_ЯЗЫК", "") or "")
    if not язык:
        для_чтения = ("настройки.json", "settings.json", "nastroyki.json",
                      "настройки_панели.json")
        папки = (Path(__file__).parent, Path(os.environ.get("APPDATA", ".")) / "FluxCore")
        for имя_файла in для_чтения:
            for папка in папки:
                путь = папка / имя_файла
                if путь.exists():
                    try:
                        данные = json.loads(путь.read_text(encoding="utf-8"))
                    except (ValueError, OSError):
                        данные = {}
                    if isinstance(данные, dict):
                        for ключ in ("язык", "language", "интерфейс", "ui_language"):
                            if ключ in данные:
                                язык = str(данные[ключ] or "")
                                break
                if язык:
                    break
            if язык:
                break
    низ = язык.strip().lower()
    англ = низ in ("english", "английский", "en", "en-us", "en_us", "english (en)")
    _ЯЗЫК_КЭШ["значение"] = англ
    return англ


def сбросить_кэш():
    """Сбрасывает кэш языка: панель вызывает после смены языка в настройках."""
    _ЯЗЫК_КЭШ["значение"] = None


_UI_EN = {
    "ИНСТРУКЦИЯ: %s": "INSTRUCTIONS: %s",
    "ИНСТРУКЦИЯ: %s\n\n%s": "INSTRUCTIONS: %s\n\n%s",
    "Что делает:": "What it does:",
    "Поля ввода:": "Input fields:",
    "Что вернёт:": "What it returns:",
    "Как пользоваться:": "How to use:",
    "уточните в описании инструмента": "see the tool description",
    "(нет полей)": "(no input fields)",
    "(ничего не возвращает)": "(returns nothing)",
    "Запустить": "Run",
    "Копировать результат": "Copy result",
    "Очистить": "Clear",
    "Закрыть": "Close",
    "Инструкция": "Instructions",
    "Справка": "Help",    '  (полей ввода нет — просто нажмите «Запустить»)': '  (no input fields - just press Run)',
    '  1. Заполните поля по подсказкам выше (необязательные можно оставить пустыми).': '  1. Fill in the fields using the hints above (optional ones can be left empty).',
    '  2. Нажмите «Запустить» — результат появится в поле ниже.': '  2. Press Run - the result will appear in the field below.',
    '  3. «Копировать результат» кладёт его в буфер обмена.': '  3. "Copy result" puts it into the clipboard.',
    '  4. Если случится ошибка, она появится в том же поле со словом «Ошибка:».': '  4. If an error occurs, it will appear in the same field starting with "Error:".',
    'Ошибка: ': 'Error: ',
    'Ошибка:': 'Error:',
}


def _тр(текст):
    """Перевод строки интерфейса на выбранный язык."""
    if _язык_английский():
        return _UI_EN.get(текст, текст)
    return текст

def _slit_opis(opis):
    """Описание с english-блоком или словником из language_core."""
    if isinstance(opis, dict) and _язык_английский():
        angl = opis.get("english")
        if isinstance(angl, dict):
            slito = dict(opis)
            slito.update(angl)
            return slito
        try:
            import language_core as _yadro
            f = getattr(_yadro, "языковой_опис", None)
            if callable(f):
                return f(opis)
        except Exception:
            pass
    return opis


имя_настроек = "nastroyki_okon.json"


def путь_настроек():
    if getattr(sys, "frozen", False):
        папка = Path(os.environ.get("APPDATA", ".")) / "FluxCore"
    else:
        папка = Path(__file__).parent
    return папка / имя_настроек


def прочитать():
    п = путь_настроек()
    if not п.exists():
        return {}
    try:
        данные = json.loads(п.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    return данные if isinstance(данные, dict) else {}


def сохранить(данные):
    п = путь_настроек()
    try:
        п.parent.mkdir(parents=True, exist_ok=True)
        п.write_text(json.dumps(данные, ensure_ascii=False, indent=2),
                     encoding="utf-8")
        return True
    except OSError:
        return False


def _собрать_инструкцию(имя, опис):
    """Справка по инструменту из его описания. Если в описании есть
    готовое поле "инструкция" — оно выводится как есть, без пересборки."""
    имя = str(имя or "инструмент")
    if not isinstance(опис, dict):
        опис = {}
    англ = опис.get("english") if isinstance(опис.get("english"), dict) else {}
    if англ and _язык_английский():
        готовая_англ = str(англ.get("инструкция") or "").strip()
        if готовая_англ:
            return "INSTRUCTIONS: %s\n\n%s" % (имя, готовая_англ)
        опис = dict(опис)
        если_делает = str(англ.get("что_делает") or "").strip()
        if если_делает:
            опис["что_делает"] = если_делает
        if isinstance(англ.get("вход"), dict):
            опис["вход"] = англ["вход"]
        if isinstance(англ.get("выход"), dict):
            опис["выход"] = англ["выход"]
    готовая = str(опис.get("инструкция") or "").strip()
    if готовая:
        return _тр("ИНСТРУКЦИЯ: %s\n\n%s") % (имя, готовая)

    строки = [_тр("ИНСТРУКЦИЯ: %s") % имя, ""]

    делает = str(опис.get("что_делает") or опис.get("описание") or "").strip()
    строки.append(_тр("Что делает:"))
    строки.append("  " + (делает or _тр("уточните в описании инструмента")))
    строки.append("")

    вход = опис.get("вход") if isinstance(опис.get("вход"), dict) else {}
    строки.append(_тр("Поля ввода:"))
    имя_поля_fn = getattr(_ядро(), "имя_поля", None)
    if вход:
        for поле, подсказка in вход.items():
            поле_вид = имя_поля_fn(поле) if callable(имя_поля_fn) else поле
            строки.append("  • %s — %s" % (поле_вид, str(подсказка or "").strip()))
    else:
        строки.append(_тр("  (полей ввода нет — просто нажмите «Запустить»)"))
    строки.append("")

    выход = опис.get("выход") if isinstance(опис.get("выход"), dict) else {}
    if выход:
        строки.append(_тр("Что вернёт:"))
        for ключ, смысл in выход.items():
            ключ_вид = имя_поля_fn(ключ) if callable(имя_поля_fn) else ключ
            строки.append("  • %s — %s" % (ключ_вид, str(смысл or "").strip()))
        строки.append("")

    строки.append(_тр("Как пользоваться:"))
    строки.append(_тр("  1. Заполните поля по подсказкам выше (необязательные можно оставить пустыми)."))
    строки.append(_тр("  2. Нажмите «Запустить» — результат появится в поле ниже."))
    строки.append(_тр("  3. «Копировать результат» кладёт его в буфер обмена."))
    строки.append(_тр("  4. Если случится ошибка, она появится в том же поле со словом «Ошибка:»."))
    return "\n".join(строки)


class Менеджер:
    """Хранит открытые окна, не создаёт дубликатов, перекрашивается темой."""

    def __init__(self, панель=None):
        self.панель = панель
        self.цвета = {}
        self.окна = {}
        self.записи = {}
        self.настройки = прочитать()

    def обновить_тему(self, цвета):
        self.цвета = цвета or {}
        for окно in self.окна.values():
            if окно.виден():
                окно.перекрасить(self.цвета)

    def открыть(self, имя, запись, цвета=None):
        """имя — ключ реестра, запись — его запись {описание, данные, тип}."""
        if not _ЕСТЬ_TK:
            return None
        if цвета:
            self.цвета = цвета
        if isinstance(запись, dict):
            self.записи[имя] = запись
        старое = self.окна.get(имя)
        if старое is not None and старое.виден():
            старое.поднять()
            return старое
        окно = Окно(self, имя, запись)
        self.окна[имя] = окно
        return окно


if _ЕСТЬ_TK:

    class Окно:
        def __init__(self, менеджер, имя, запись):
            self.менеджер = менеджер
            self.имя = имя
            опис = запись.get("описание", {}) if isinstance(запись, dict) else {}
            if not isinstance(опис, dict):
                опис = {}
            # добор полей: если во входе меньше полей, чем в подсказках,
            # значит реестр отдал неполное описание — дополняем и показываем заметку
            вход_полей = опис.get("вход") if isinstance(опис.get("вход"), dict) else {}
            подск = опис.get("подсказки")
            if isinstance(подск, list):
                подск = {s.split(":", 1)[0].strip(): (s.split(":", 1)[1].strip()
                                                      if ":" in s else "")
                         for s in подск if isinstance(s, str)}
            if not isinstance(подск, dict):
                подск = {}
            if подск and len(вход_полей) < len(подск):
                полный = dict(подск)
                полный.update(вход_полей)
                вход_полей = полный
                опис["вход"] = вход_полей
            self.опис = _slit_opis(опис)
            тема = менеджер.цвета or {}
            фон = тема.get("фон", "#232323")
            ц = тема
            сам = self
            сам_окно = self.окно = tk.Toplevel()
            сам_окно.title(опис.get("имя", имя))
            геометрия = менеджер.настройки.get(имя, {}).get("геометрия", "520x420")
            сам_окно.geometry(геометрия)
            сам_окно.configure(bg=фон)

            def при_закрытии():
                менеджер.настройки[имя] = {"геометрия": сам_окно.winfo_geometry()}
                сохранить(менеджер.настройки)
                сам_окно.destroy()

            сам_окно.protocol("WM_DELETE_WINDOW", при_закрытии)

            опис_виджет = tk.Label(сам_окно, text=self.опис.get("что_делает", ""),
                                   bg=фон, fg=ц.get("текст", "#e8e8e8"),
                                   wraplength=480, justify="left")
            опис_виджет.pack(fill="x", padx=8, pady=(8, 4))

            self.входы = {}
            для_полей = list((self.опис.get("вход") or {}).items())
            имя_поля_fn = getattr(_ядро(), "имя_поля", None)
            for н, (поле, подсказка) in enumerate(для_полей):
                поле_вид = имя_поля_fn(поле) if callable(имя_поля_fn) else поле
                ярлык = tk.Label(сам_окно, text="%s (%s):" % (поле_вид, str(подсказка)[:70]),
                                 bg=фон, fg=ц.get("текст", "#e8e8e8"))
                ярлык.pack(anchor="w", padx=8)
                вход = tk.Entry(сам_окно, bg=ц.get("поле", "#1e1e1e"),
                                fg=ц.get("текст", "#e8e8e8"),
                                insertbackground=ц.get("текст", "#e8e8e8"))
                старое = менеджер.настройки.get(имя, {}).get("поля", {}).get(поле, "")
                if старое:
                    вход.insert(0, старое)
                вход.pack(fill="x", padx=8, pady=(0, 6))
                self.входы[поле] = вход

            строка_кнопок = tk.Frame(сам_окно, bg=фон)
            строка_кнопок.pack(fill="x", padx=8)
            для_кнопок = ((_тр("Запустить"), сам.запустить),
                          (_тр("Инструкция"), сам.инструкция),
                          (_тр("Копировать результат"), сам.копировать),
                          (_тр("Очистить"), сам.очистить))
            for подпись, метод in для_кнопок:
                кнопка = tk.Button(строка_кнопок, text=подпись,
                                   bg=ц.get("панель", "#2b2b2b"),
                                   fg=ц.get("текст", "#e8e8e8"),
                                   activebackground=ц.get("акцент", "#b03a3a"),
                                   activeforeground="#ffffff", relief="groove",
                                   command=метод)
                кнопка.pack(side="left", padx=(0, 6), pady=4)

            self.результат = scrolledtext.ScrolledText(сам_окно, height=12,
                                                       bg=ц.get("поле", "#1e1e1e"),
                                                       fg=ц.get("текст", "#e8e8e8"),
                                                       insertbackground=ц.get("текст", "#e8e8e8"))
            self.результат.pack(fill="both", expand=True, padx=8, pady=(4, 8))
            self.очередь = queue.Queue()
            сам_окно.after(150, сам.проверить_очередь)

        def виден(self):
            try:
                return bool(self.окно.winfo_exists())
            except Exception:
                return False

        def поднять(self):
            try:
                self.окно.deiconify()
                self.окно.lift()
                self.окно.focus_force()
            except Exception:
                pass

        def перекрасить(self, ц):
            if not self.виден():
                return
            фон = ц.get("фон", "#232323")
            self.окно.configure(bg=фон)
            for виджет in self.окно.winfo_children():
                try:
                    виджет.configure(bg=фон)
                except Exception:
                    pass

        def собрать_значения(self):
            return {поле: вход.get() for поле, вход in self.входы.items()}

        def инструкция(self):
            опис = self.опис
            if not опис:
                менедж_записи = getattr(self.менеджер, "записи", None)
                if isinstance(менедж_записи, dict):
                    опис = менедж_записи.get(self.имя, {}).get("описание", {})
            текст = _собрать_инструкцию(self.имя, опис)
            self.результат.delete("1.0", "end")
            self.результат.insert("1.0", текст)

        def запустить(self):
            сам = self
            значения = self.собрать_значения()
            настр = сам.менеджер.настройки.setdefault(сам.имя, {})
            настр["поля"] = значения
            сохранить(сам.менеджер.настройки)
            панель = сам.менеджер.панель
            реестр_ = getattr(панель, "реестр", None)

            def работа():
                try:
                    import tools_core
                    вывод = tools_core.запустить(сам.имя, значения, реестр_=реестр_)
                    сам.очередь.put(("ок", json.dumps(вывод, ensure_ascii=False, indent=2)
                                     if isinstance(вывод, dict) else str(вывод)))
                except Exception as ошибка:
                    сам.очередь.put(("ошибка", str(ошибка)))

            threading.Thread(target=работа, daemon=True).start()

        def проверить_очередь(self):
            try:
                вид, значение = self.очередь.get_nowait()
                self.результат.delete("1.0", "end")
                текст = (_тр("Ошибка: ") + значение) if вид == "ошибка" else значение
                self.результат.insert("1.0", текст)
            except queue.Empty:
                pass
            if self.виден():
                self.окно.after(150, self.проверить_очередь)

        def копировать(self):
            текст = self.результат.get("1.0", "end").strip()
            if текст:
                self.окно.clipboard_clear()
                self.окно.clipboard_append(текст)

        def очистить(self):
            self.результат.delete("1.0", "end")

else:

    class Окно:
        def __init__(self, менеджер, имя, запись):
            raise RuntimeError("tkinter недоступен")


if __name__ == "__main__":
    import tempfile
    ошибок = 0
    врем = Path(tempfile.mkdtemp()) / имя_настроек
    путь_настроек = lambda: врем  # noqa: самотест подменяет путь
    if прочитать() != {}:
        print("FAIL 1"); ошибок += 1
    сохранить({"Инструмент": {"геометрия": "400x300", "поля": {"текст": "привет"}}})
    данные = прочитать().get("Инструмент", {})
    if данные.get("поля", {}).get("текст") != "привет":
        print("FAIL 2"); ошибок += 1
    if данные.get("геометрия") != "400x300":
        print("FAIL 3"); ошибок += 1
    врем.write_text("{битый", encoding="utf-8")
    if прочитать() != {}:
        print("FAIL 4"); ошибок += 1
    менеджер = Менеджер()
    менеджер.обновить_тему({"фон": "#000000"})
    if менеджер.окна != {}:
        print("FAIL 5"); ошибок += 1
    # сборка инструкции: полный опис, пустой, не-словарь, готовая справка
    проба = _собрать_инструкцию("тест", {"что_делает": "делает дело",
                                         "вход": {"текст": "что обработать"},
                                         "выход": {"итог": "результат"}})
    if _тр("Поля ввода:") not in проба or "• текст —" not in проба:
        print("FAIL 6"); ошибок += 1
    проба2 = _собрать_инструкцию("тест", {})
    if "полей ввода нет" not in проба2:
        print("FAIL 7"); ошибок += 1
    if _собрать_инструкцию("тест", None) != проба2:
        print("FAIL 8"); ошибок += 1
    проба3 = _собрать_инструкцию("тест", {"инструкция": "своё слово"})
    if not проба3.endswith("своё слово"):
        print("FAIL 9"); ошибок += 1
    print("окна: FAIL" if ошибок else "окна: 9 из 9 ok")