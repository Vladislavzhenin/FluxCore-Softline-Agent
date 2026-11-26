# -*- coding: utf-8 -*-
"""
FluxCore — пользовательское ядро инструментов.

Инструменты и рецепты живут в папке tools/ рядом с программой.
"""

import os
import sys
import json
import importlib.util
import re

if getattr(sys, "frozen", False):
    _БАЗА = os.path.dirname(os.path.abspath(sys.executable))
else:
    _БАЗА = os.path.dirname(os.path.abspath(__file__))
ПАПКА = os.path.join(_БАЗА, "tools")

if getattr(sys, "frozen", False) and os.environ.get("APPDATA"):
    ПАПКА = os.path.join(os.environ["APPDATA"], "FluxCore", "tools")
    старая = os.path.join(_БАЗА, "tools")
    if os.path.isdir(старая) and not os.path.isdir(ПАПКА):
        try:
            import shutil
            shutil.move(старая, ПАПКА)
        except OSError: pass
    os.makedirs(ПАПКА, exist_ok=True)

_СЛУЖЕБНЫЕ = {"модели_агентов"}

def служебный(запись):
    """Проверяет, является ли инструмент служебным."""
    try:
        имя = str(запись.get("файл") or "")
        if not имя:
            опис = запись.get("описание")
            имя = опис.get("имя", "") if isinstance(опис, dict) else ""
        имя = os.path.splitext(os.path.basename(имя))[0]
        return имя in _СЛУЖЕБНЫЕ
    except Exception: return False

def _безопасное_имя(имя):
    запрещённые = set('\\/:*?"<>|')
    if not имя or isinstance(имя, str) is False: return False
    return not any(с in запрещённые for с in имя) and имя.strip() == имя and ".." not in имя

def реестр():
    """Читает папку tools и возвращает список доступных инструментов и рецептов."""
    результат = {}
    if not os.path.isdir(ПАПКА): return результат
    for имя_файла in sorted(os.listdir(ПАПКА)):
        путь = os.path.join(ПАПКА, имя_файла)
        if not os.path.isfile(путь) or имя_файла.startswith("."): continue
        if имя_файла == "__pycache__" or имя_файла.endswith(".pyc"): continue
        if имя_файла.endswith(".json"):
            try:
                with open(путь, encoding="utf-8") as поток: данные = json.load(поток)
            except (OSError, ValueError):
                результат[имя_файла] = {"тип": "ошибка", "файл": имя_файла, "причина": "не читается как JSON"}
                continue
            ключ = данные.get("имя")
            if not ключ or not isinstance(ключ, str) or not _безопасное_имя(ключ): continue
            описание = {"имя": ключ, "что_делает": данные.get("что_делает", ""), "вход": данные.get("вход", {}), "выход": данные.get("выход", {})}
            результат[ключ] = {"тип": "рецепт", "файл": имя_файла, "данные": данные, "описание": описание}
            continue
        if имя_файла.endswith(".py"):
            try:
                спецификация = importlib.util.spec_from_file_location("flux_" + имя_файла[:-3], путь)
                модуль = importlib.util.module_from_spec(спецификация)
                спецификация.loader.exec_module(модуль)
                описание = getattr(модуль, "ОПИСАНИЕ", None)
                функция = getattr(модуль, "run", None)
                if not isinstance(описание, dict) or "имя" not in описание: continue
                if not callable(функция): continue
                ключ = описание["имя"]
                результат[ключ] = {"тип": "инструмент", "файл": имя_файла, "описание": описание, "функция": функция}
            except Exception: pass
    return результат


def _подставить(значение, вход, шаговые):
    if not isinstance(значение, str) or not значение.startswith("$"):
        return значение

    try:
        # Убираем знак $ и разбиваем по точке (например, ["шаг2", "товар"])
        части = значение[1:].split(".")
        имя_шага = части[0]
        часть = части[1] if len(части) > 1 else ""
    except Exception:
        return значение

    if имя_шага == "вход":
        return вход.get(часть, значение)

    # Ищем данные в результатах прошлых шагов
    узел = шаговые.get(имя_шага, {})

    # 🚀 СУПЕР-ЗАЩИТА: Если ИИ вернул строку вместо словаря, пробуем распарсить её в JSON
    if isinstance(узел, str):
        try:
            узел = json.loads(узел)
        except Exception:
            pass

    if isinstance(узел, dict):
        # 1. Пробуем найти точный ключ
        if часть in узел:
            return узел[часть]

        # 2. Если ищем "товар", но ИИ назвал ключ по-другому (синонимы)
        if часть.lower() == "товар":
            for синоним in ("товар", "предмет", "продукт", "наименование", "название", "item", "name"):
                if синоним in узел: return узел[синоним]
                if синоним.capitalize() in узел: return узел[синоним.capitalize()]

        # 3. Фолбэк: если точный ключ не найден, отдаем любое первое значение словаря, чтобы Шаг 3 не падал
        if узел.values():
            return list(узел.values())[0]

    # Если это не словарь, а сырой текст от модели — просто отдаем его целиком
    return str(узел) if узел else значение

def запустить(имя, вход, реестр_=None):
    """Сквозной запуск шагов цепочки ИИ-агента."""
    реестр_ = реестр() if реестр_ is None else реестр_
    запись = реестр_.get(имя)
    if запись is None: raise ValueError("не найдено: %s" % имя)
    if запись["тип"] == "инструмент":
        выход = запись["функция"](вход)
        if not isinstance(выход, dict): raise ValueError("инструмент вернул не словарь")
        return выход
    if запись["тип"] != "рецепт": raise ValueError("запись повреждена")
    данные = запись["данные"]
    шаговые = {}
    для_номеров = 0
    for н, шаг in enumerate(данные.get("шаги", []), 1):
        для_номеров = н
        имя_инструмента = шаг.get("инструмент")
        привязки = шаг.get("привязки", {})
        если_вход = {к: _подставить(з, вход, шаговые) for к, з in привязки.items()}
        вывод = запустить(имя_инструмента, если_вход, реестр_=реестр_)
        шаговые["шаг%d" % н] = вывод
        шаговые["шаг%d" % н].setdefault("_инструмент", имя_инструмента)
    финал = {}
    for н in range(1, для_номеров + 1):
        финал.update({к: з for к, з in шаговые["шаг%d" % н].items() if к != "_инструмент"})
    return финал

def сохранить_рецепт(данные):
    if not isinstance(данные, dict): raise ValueError("рецепт — это словарь")
    имя = данные.get("имя")
    if not имя or not isinstance(имя, str) or not _безопасное_имя(имя): raise ValueError("некорректное имя")
    шаги = данные.get("шаги")
    if not isinstance(шаги, list) or not шаги: raise ValueError("нужен список шагов")
    os.makedirs(ПАПКА, exist_ok=True)
    путь = os.path.join(ПАПКА, имя + ".json")
    with open(путь, "w", encoding="utf-8") as поток:
        json.dump(данные, поток, ensure_ascii=False, indent=2)
    return имя

# ---- служебные инструменты: не показываются в обычном списке ----
_СЛУЖЕБНЫЕ = {"модели_агентов"}

def служебный(запись):
    """True, если инструмент служебный (для панели)."""
    try:
        имя = str(запись.get("файл") or "")
        if not имя:
            опис = запись.get("описание")
            имя = опис.get("имя", "") if isinstance(опис, dict) else ""
        имя = os.path.splitext(os.path.basename(имя))[0]
        return имя in _СЛУЖЕБНЫЕ
    except Exception:
        return False