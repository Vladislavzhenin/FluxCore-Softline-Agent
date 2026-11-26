# -*- coding: utf-8 -*-
"""Отзывы FluxCore: локальный журнал + открытие Issues на GitHub. Без почты."""
import json, sys, webbrowser, urllib.parse
from pathlib import Path

имя_файла = "otzyvy.json"
типы = ["Чего не хватает", "Что лучше исправить", "Ошибка"]


def путь_файла():
    if getattr(sys, "frozen", False):
        база = Path(sys.executable).parent
    else:
        база = Path(__file__).parent
    return база / имя_файла


def прочитать():
    п = путь_файла()
    if not п.exists():
        return []
    try:
        данные = json.loads(п.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []
    return данные if isinstance(данные, list) else []


def добавить(тип, текст):
    if not (текст or "").strip():
        raise ValueError("Пустой текст отзыва")
    if тип not in типы:
        raise ValueError("Неизвестный тип отзыва")
    журнал = прочитать()
    журнал.append({"тип": тип, "текст": текст.strip()})
    путь_файла().write_text(
        json.dumps(журнал, ensure_ascii=False, indent=2), encoding="utf-8")
    return журнал


def очистить():
    путь_файла().write_text("[]", encoding="utf-8")


def нормализовать_ссылку(ссылка):
    """github.com/я/проект/issues -> https://github.com/я/проект"""
    с = (ссылка or "").strip().rstrip("/")
    if с.startswith("https://"):
        с = с[len("https://"):]
    elif с.startswith("http://"):
        с = с[len("http://"):]
    части = [ч for ч in с.split("/") if ч]
    if len(части) < 3 or части[0] != "github.com":
        raise ValueError("Введите ссылку вида github.com/пользователь/проект")
    return "https://github.com/" + "/".join(части[1:3])


def сохранить_ссылку(ссылка):
    адрес = нормализовать_ссылку(ссылка)
    путь_файла().write_text(
        json.dumps({"ссылка": адрес}, ensure_ascii=False), encoding="utf-8")
    return адрес


def прочитать_ссылку():
    п = путь_файла()
    if not п.exists():
        return ""
    try:
        данные = json.loads(п.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return ""
    return данные.get("ссылка", "") if isinstance(данные, dict) else ""


def открыть_заявку(ссылка, тип, текст):
    """Открывает готовую форму Issue в браузере. True — открылось."""
    if not (текст or "").strip():
        raise ValueError("Пустой текст отзыва")
    адрес = нормализовать_ссылку(ссылка)
    заголовок = "[" + тип + "] отзыв из FluxCore"
    полный = (адрес + "/issues/new?title=" + urllib.parse.quote(заголовок)
              + "&body=" + urllib.parse.quote(текст.strip()))
    try:
        webbrowser.open(полный)
        return True
    except OSError:
        return False


if __name__ == "__main__":
    import tempfile
    ошибок = 0
    врем = Path(tempfile.mkdtemp()) / имя_файла
    путь_файла = lambda: врем  # noqa: самотест подменяет путь
    if прочитать() != []:
        print("FAIL 1"); ошибок += 1
    try:
        добавить("Ошибка", "  ")
        print("FAIL 2"); ошибок += 1
    except ValueError:
        pass
    try:
        добавить("нет такого", "текст")
        print("FAIL 3"); ошибок += 1
    except ValueError:
        pass
    добавить("Ошибка", "не запускается")
    добавить("Чего не хватает", "кнопки")
    if len(прочитать()) != 2:
        print("FAIL 4"); ошибок += 1
    if сохранить_ссылку("github.com/я/проект/issues") != "https://github.com/я/проект":
        print("FAIL 5"); ошибок += 1
    if прочитать_ссылку() != "https://github.com/я/проект":
        print("FAIL 6"); ошибок += 1
    try:
        нормализовать_ссылку("")
        print("FAIL 7"); ошибок += 1
    except ValueError:
        pass
    врем.write_text("{битый", encoding="utf-8")
    if прочитать_ссылку() != "" or прочитать() != []:
        print("FAIL 8"); ошибок += 1
    print("отзывы: FAIL" if ошибок else "отзывы: 8 из 8 ok")
