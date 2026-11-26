# -*- coding: utf-8 -*-
"""
FluxCore — визуальный сборщик агентов (рецептов).

Вместо ручного JSON: перетаскиваешь инструменты мышкой в список шагов,
называешь агента и описываешь, что он делает. Привязки полей собираются
выпадающими списками ($вход.X, $шагN.Y), а можно вписать и обычное значение.
Сохранение идёт через tools_core.сохранить_рецепт — все проверки ссылок
выполняются как раньше.

Подключение (dev_panel.py и panel_user.py):
    try:
        import recipe_builder
    except ImportError:
        recipe_builder = None

И рядом с кнопкой «Сохранить рецепт» в админке:
    if recipe_builder:
        tk.Button(фрейм_рецептов, text="Собрать агента мышкой",
                  command=lambda: recipe_builder.открыть(self, self.цвета)
                  ).pack(side="left", padx=(0, 6))

Самотест (без GUI, на временном хранилище):
    python recipe_builder.py самотест
"""

import tempfile

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext
    _ЕСТЬ_TK = True
except ImportError:
    _ЕСТЬ_TK = False

import tools_core


# -------------------------------------------------- сборка рецепта (без GUI)

def собрать(имя, что_делает, вход, шаги):
    """Собирает словарь рецепта. шаги — список (имя_инструмента, привязки).

    Ссылки вида $вход.X на необъявленные поля автоматически добавляются
    во вход агента с подсказкой «поле входа агента».
    """
    имя = (имя or "").strip()
    if not имя:
        raise ValueError("дай агенту имя")
    if not шаги:
        raise ValueError("перенеси хотя бы один инструмент в шаги")
    вход = dict(вход)
    для_ключей = set(вход.keys())
    for _, привязки in шаги:
        for значение in привязки.values():
            if isinstance(значение, str) and значение.startswith("$вход."):
                ключ = значение.split(".", 1)[1]
                if ключ not in для_ключей:
                    вход.setdefault(ключ, "поле входа агента")
                    для_ключей.add(ключ)
    шаги_чистые = [{"инструмент": и,
                    "привязки": {к: з for к, з in п.items() if з}}
                   for и, п in шаги]
    return {
        "имя": имя,
        "что_делает": (что_делает or "").strip(),
        "вход": вход,
        "выход": {},
        "шаги": шаги_чистые,
    }


def сохранить(данные, панель=None):
    """Пишет рецепт на диск и обновляет панель, из которой открыли сборку."""
    имя = tools_core.сохранить_рецепт(данные)
    if панель is not None:
        try:
            лог = getattr(панель, "лог", None)
            if callable(лог):
                лог("рецепт сохранён: %s" % имя)
        except Exception:
            pass
        try:
            обновить = (getattr(панель, "обновить_админку", None)
                        if getattr(панель, "экран", "обычная") == "админка"
                        else getattr(панель, "обновить_список", None))
            if callable(обновить):
                обновить()
        except Exception:
            pass
    return имя
# -------------------------------------------------- окно сборки

def открыть(панель, цвета=None):
    """Открывает окно сборщика. панель — объект Панель из dev_panel."""
    if not _ЕСТЬ_TK:
        return None
    return Сборщик(панель, цвета).окно


if _ЕСТЬ_TK:

    class _Прокручиваемый(tk.Frame):
        """Фрейм с вертикальной прокруткой."""

        def __init__(self, родитель, фон):
            super().__init__(родитель, bg=фон)
            канвас = tk.Canvas(self, bg=фон, highlightthickness=0)
            полоса = tk.Scrollbar(self, command=канвас.yview)
            канвас.configure(yscrollcommand=полоса.set)
            канвас.pack(side="left", fill="both", expand=True)
            полоса.pack(side="right", fill="y")
            внутри = tk.Frame(канвас, bg=фон)
            канвас.create_window((0, 0), window=внутри, anchor="nw")
            внутри.bind("<Configure>",
                        lambda е: канвас.configure(
                            scrollregion=канвас.bbox("all")))
            self.внутри = внутри

    class Сборщик:
        """Окно: имя агента, описание, шаги перетаскиванием, привязки."""

        def __init__(self, панель, цвета=None):
            self.панель = панель
            self.ц = цвета or {}
            реестр_ = getattr(панель, "реестр", None) or tools_core.реестр()
            self.реестр_ = реестр_
            self.доступные = sorted(
                имя for имя, запись in реестр_.items()
                if запись.get("тип") == "инструмент")
            self.шаги = []
            self.поля_входа = []          # [(StringVar поле, StringVar подсказка)]
            self.привязки = {}            # (номер_шага, поле) -> Combobox

            фон = self.ц.get("фон", "#232323")
            текст = self.ц.get("текст", "#e8e8e8")
            поле_ц = self.ц.get("поле", "#1e1e1e")
            панель_ц = self.ц.get("панель", "#2b2b2b")

            окно = self.окно = tk.Toplevel()
            окно.title("Собрать агента")
            окно.geometry("780x680")
            окно.configure(bg=фон)

            верх = tk.Frame(окно, bg=фон)
            верх.pack(fill="x", padx=8, pady=(8, 2))
            tk.Label(верх, text="Имя агента:", bg=фон, fg=текст).grid(
                row=0, column=0, sticky="w")
            self.имя_поле = tk.Entry(верх, bg=поле_ц, fg=текст,
                                     insertbackground=текст)
            self.имя_поле.grid(row=0, column=1, sticky="we", padx=6, pady=2)
            tk.Label(верх, text="Что делает (одно предложение):",
                     bg=фон, fg=текст).grid(row=1, column=0, sticky="w")
            self.описание_поле = tk.Entry(верх, bg=поле_ц, fg=текст,
                                          insertbackground=текст)
            self.описание_поле.grid(row=1, column=1, sticky="we", padx=6, pady=2)
            верх.columnconfigure(1, weight=1)

            середина = tk.Frame(окно, bg=фон)
            середина.pack(fill="both", expand=True, padx=8, pady=4)

            левая = tk.Frame(середина, bg=фон)
            левая.pack(side="left", fill="both", expand=True)
            tk.Label(левая, text="Инструменты (перетащи вправо или дважды кликни):",
                     bg=фон, fg=текст).pack(anchor="w")
            self.список_источник = tk.Listbox(
                левая, bg=поле_ц, fg=текст,
                selectbackground=self.ц.get("акцент", "#b03a3a"))
            self.список_источник.pack(fill="both", expand=True, pady=(2, 4))
            for имя in self.доступные:
                что = (реестр_[имя].get("описание", {}) or {}).get(
                    "что_делает", "")
                строка = имя + (" — %s" % что if что else "")
                self.список_источник.insert("end", строка)
            self.список_источник.bind(
                "<Double-Button-1>", self._двойной_клик)

            правая = tk.Frame(середина, bg=фон)
            правая.pack(side="left", fill="both", expand=True, padx=(8, 0))
            tk.Label(правая, text="Шаги агента (сверху вниз):",
                     bg=фон, fg=текст).pack(anchor="w")
            self.список_шагов = tk.Listbox(
                правая, bg=поле_ц, fg=текст,
                selectbackground=self.ц.get("акцент", "#b03a3a"))
            self.список_шагов.pack(fill="both", expand=True, pady=(2, 4))
            строка_кнопок = tk.Frame(правая, bg=фон)
            строка_кнопок.pack(fill="x")
            для_кнопок = (("→ Добавить", self._из_выделенного),
                          ("↑ Вверх", lambda: self._сдвинуть(-1)),
                          ("↓ Вниз", lambda: self._сдвинуть(1)),
                          ("✕ Убрать", self._убрать))
            for подпись, метод in для_кнопок:
                tk.Button(строка_кнопок, text=подпись, bg=панель_ц, fg=текст,
                          activebackground=self.ц.get("акцент", "#b03a3a"),
                          activeforeground="#ffffff", relief="groove",
                          command=метод).pack(side="left", padx=(0, 4), pady=2)

            блок_входа = tk.LabelFrame(
                окно, text="Вход агента (поля, которые спросят у пользователя)",
                bg=фон, fg=текст)
            блок_входа.pack(fill="x", padx=8, pady=4)
            self.рамка_входа = tk.Frame(блок_входа, bg=фон)
            self.рамка_входа.pack(fill="x", padx=4, pady=2)
            tk.Button(блок_входа, text="+ поле входа", bg=панель_ц, fg=текст,
                      relief="groove",
                      command=self._добавить_поле_входа).pack(
                          anchor="w", padx=4, pady=2)

            блок_привязок = tk.LabelFrame(
                окно, text="Привязки шагов (откуда каждый инструмент берёт данные)",
                bg=фон, fg=текст)
            блок_привязок.pack(fill="both", expand=True, padx=8, pady=4)
            self.рамка_привязок = _Прокручиваемый(блок_привязок, фон)
            self.рамка_привязок.pack(fill="both", expand=True, padx=2, pady=2)

            низ = tk.Frame(окно, bg=фон)
            низ.pack(fill="x", padx=8, pady=(2, 8))
            tk.Button(низ, text="Сохранить агента", bg=панель_ц, fg=текст,
                      activebackground=self.ц.get("акцент", "#b03a3a"),
                      activeforeground="#ffffff", relief="groove",
                      command=self._сохранить).pack(side="right")

            # перетаскивание мышкой между списками и внутри шагов
            for список in (self.список_источник, self.список_шагов):
                список.bind("<Button-1>", self._начало_перетаскивания)
                список.bind("<ButtonRelease-1>", self._конец_перетаскивания)

            self._добавить_поле_входа()
            self._перерисовать_шаги()

        # ------------------------------------------------ операции со шагами

        def _имя_инструмента(self, строка):
            return строка.split(" — ", 1)[0].strip()

        def _двойной_клик(self, событие):
            список = событие.widget
            индекс = список.nearest(событие.y)
            if 0 <= индекс < список.size() and список is self.список_источник:
                self._добавить_шаг(self._имя_инструмента(список.get(индекс)))

        def _из_выделенного(self):
            выделение = self.список_источник.curselection()
            if выделение:
                имя = self._имя_инструмента(
                    self.список_источник.get(выделение[0]))
                self._добавить_шаг(имя)

        def _добавить_шаг(self, имя):
            if имя not in self.реестр_:
                return
            self.шаги.append(имя)
            self._перерисовать_шаги()

        def _убрать(self):
            выделение = self.список_шагов.curselection()
            if выделение:
                индекс = выделение[0]
                del self.шаги[индекс]
                self._перерисовать_шаги()
                if self.шаги:
                    self.список_шагов.selection_set(min(индекс, len(self.шаги) - 1))

        def _сдвинуть(self, дельта):
            выделение = self.список_шагов.curselection()
            if not выделение:
                return
            индекс = выделение[0]
            новый = индекс + дельта
            if not 0 <= новый < len(self.шаги):
                return
            self.шаги[индекс], self.шаги[новый] = (
                self.шаги[новый], self.шаги[индекс])
            self._перерисовать_шаги()
            self.список_шагов.selection_set(новый)

        def _начало_перетаскивания(self, событие):
            список = событие.widget
            self._тащим = (список, список.nearest(событие.y))

        def _конец_перетаскивания(self, событие):
            источник, индекс = getattr(self, "_тащим", (None, None))
            self._тащим = None
            if источник is None:
                return
            цель = self.окно.winfo_containing(событие.x_root, событие.y_root)
            if цель is not self.список_шагов:
                return
            if источник is self.список_шагов:
                позиция = self.список_шагов.nearest(событие.y)
                if 0 <= индекс < len(self.шаги) and 0 <= позиция <= len(self.шаги):
                    имя = self.шаги.pop(индекс)
                    self.шаги.insert(позиция if позиция <= индекс
                                     else позиция - 1, имя)
                    self._перерисовать_шаги()
            elif источник is self.список_источник:
                if 0 <= индекс < len(self.доступные):
                    self._добавить_шаг(self.доступные[индекс])

        # ------------------------------------------------ поля входа агента

        def _добавить_поле_входа(self):
            фон = self.ц.get("фон", "#232323")
            текст = self.ц.get("текст", "#e8e8e8")
            поле_ц = self.ц.get("поле", "#1e1e1e")
            панель_ц = self.ц.get("панель", "#2b2b2b")
            строка = tk.Frame(self.рамка_входа, bg=фон)
            строка.pack(fill="x", pady=1)
            поле = tk.StringVar()
            подсказка = tk.StringVar()
            п = tk.Entry(строка, textvariable=поле, width=22,
                         bg=поле_ц, fg=текст, insertbackground=текст)
            п.pack(side="left")
            п2 = tk.Entry(строка, textvariable=подсказка, width=40,
                          bg=поле_ц, fg=текст, insertbackground=текст)
            п2.pack(side="left", padx=(6, 4), fill="x", expand=True)
            пара = (поле, подсказка)

            def убрать():
                if пара in self.поля_входа:
                    self.поля_входа.remove(пара)
                строка.destroy()
                self._перерисовать_привязки()

            tk.Button(строка, text="✕", bg=панель_ц, fg=текст,
                      relief="groove", command=убрать).pack(side="left")
            self.поля_входа.append(пара)

        def _вход_агента(self):
            вход = {}
            for поле, подсказка in self.поля_входа:
                имя = поле.get().strip()
                if имя:
                    вход[имя] = подсказка.get().strip() or "поле входа агента"
            return вход

        # ------------------------------------------------ отрисовка списков

        def _перерисовать_шаги(self):
            self.список_шагов.delete(0, "end")
            for н, имя in enumerate(self.шаги, 1):
                self.список_шагов.insert("end", "%d. %s" % (н, имя))
            self._перерисовать_привязки()

        def _перерисовать_привязки(self):
            фон = self.ц.get("фон", "#232323")
            текст = self.ц.get("текст", "#e8e8e8")
            внутри = self.рамка_привязок.внутри
            for ребёнок in внутри.winfo_children():
                ребёнок.destroy()
            self.привязки = {}
            вход_агента = sorted(self._вход_агента().keys())
            for н, имя in enumerate(self.шаги, 1):
                опис = (self.реестр_[имя].get("описание", {}) or {})
                строка = tk.Frame(внутри, bg=фон)
                строка.pack(fill="x", pady=(6, 1))
                tk.Label(строка, text="Шаг %d: %s" % (н, имя),
                         bg=фон, fg=текст).pack(anchor="w")
                ссылки = ["$вход.%s" % к for к in вход_агента]
                for к in range(1, н):
                    если_выход = list(
                        ((self.реестр_[self.шаги[к - 1]].get(
                            "описание", {}) or {}).get("выход") or {}).keys())
                    if если_выход:
                        ссылки += ["$шаг%d.%s" % (к, поле) for поле in если_выход]
                    else:
                        ссылки.append("$шаг%d" % к)
                для_полей = list((опис.get("вход") or {}).items())
                if not для_полей:
                    tk.Label(строка, text="  (у инструмента нет полей входа)",
                             bg=фон, fg=текст).pack(anchor="w")
                for поле, подсказка in для_полей:
                    ряд = tk.Frame(внутри, bg=фон)
                    ряд.pack(fill="x", padx=16)
                    tk.Label(ряд, text="%s (%s):" % (поле, str(подсказка)[:30]),
                             bg=фон, fg=текст).pack(side="left")
                    выбор = ttk.Combobox(ряд, values=["—"] + ссылки, width=28)
                    выбор.set("—")
                    выбор.pack(side="left", padx=6)
                    self.привязки[(н, поле)] = выбор

        # ------------------------------------------------ сохранение

        def _собранные_шаги(self):
            шаги = []
            for н, имя in enumerate(self.шаги, 1):
                опис = (self.реестр_[имя].get("описание", {}) or {})
                привязки = {}
                for поле in (опис.get("вход") or {}):
                    выбор = self.привязки.get((н, поле))
                    значение = выбор.get().strip() if выбор else ""
                    if значение and значение != "—":
                        привязки[поле] = значение
                шаги.append((имя, привязки))
            return шаги

        def _сохранить(self):
            шаги = self._собранные_шаги()
            try:
                данные = собрать(self.имя_поле.get(),
                                 self.описание_поле.get(),
                                 self._вход_агента(), шаги)
                имя = сохранить(данные, панель=self.панель)
            except ValueError as ошибка:
                messagebox.showerror("Сборка агента", str(ошибка))
                return
            except Exception as ошибка:
                messagebox.showerror("Сборка агента",
                                     "не удалось сохранить: %s" % ошибка)
                return
            messagebox.showinfo(
                "Сборка агента",
                "Агент «%s» сохранён — он уже в списке панели." % имя)
            self.окно.destroy()


# ------------------------------------------------ самотест

if __name__ == "__main__":
    ошибок = 0

    def проверка(что, условие):
        global ошибок
        ошибок += 0 if условие else 1
        print(("ok  " if условие else "FAIL") + "  " + что)

    старая = tools_core.ПАПКА
    tools_core.ПАПКА = tempfile.mkdtemp(prefix="flux_rb_")
    try:
        try:
            собрать("", "", {}, [])
            проверка("без имени — отказ", False)
        except ValueError:
            проверка("без имени — отказ", True)
        try:
            собрать("агент", "", {}, [])
            проверка("без шагов — отказ", False)
        except ValueError:
            проверка("без шагов — отказ", True)
        данные = собрать(
            "мой_агент", "считает и проверяет",
            {}, [("шаг_1", {"текст": "$вход.текст"}),
                 ("шаг_2", {"данные": "$шаг1.данные"})])
        проверка("ссылка $вход добавлена во вход автоматически",
                 "текст" in данные["вход"])
        проверка("шаги очищены от пустых привязок",
                 all(п for _, п in данные["шаги"]))
        имя = сохранить(данные)
        проверка("рецепт записан на диск", имя == "мой_агент")
        реестр_ = tools_core.реестр()
        проверка("рецепт виден в реестре",
                 реестр_.get("мой_агент", {}).get("тип") == "рецепт")
    finally:
        tools_core.ПАПКА = старая
    print("сборщик: FAIL" if ошибок else "сборщик: всё ok")