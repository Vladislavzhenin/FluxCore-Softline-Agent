# -*- coding: utf-8 -*-
"""Собирает public/ — версию FluxCore для GitHub.

Вырезает из dev_panel.py ВСЕ блоки между маркерами
# ==АДМИН-БЛОК== ... # ==/АДМИН-БЛОК==
и не копирует файлы авторизации. Запуск: python github_pack.py
"""
import pathlib, shutil

НАЧАЛО = "# ==АДМИН-БЛОК=="
КОНЕЦ = "# ==/АДМИН-БЛОК=="

копировать = ["language_core.py", "otzyvy_core.py", "instrukciya.py",
              "tool_windows.py", "tools_core.py", "recipe_builder.py",
              "README.md", ".gitignore", "sborka.bat",
              "panel_user.py", "FluxCore_Lite.spec", "FluxCore.ico", "settings.json"]
не_копировать = {"auth_core.py", "auth.json", "github.json", "otzyvy.json",
                 "nastroyki_okon.json", "__pycache__"}


def вырезать_админку(текст):
    """Удаляет все пары маркеров. Возвращает (новый_текст, число_вырезанных)."""
    вырезано = 0
    while True:
        i = текст.find(НАЧАЛО)
        j = текст.find(КОНЕЦ)
        if i == -1 or j == -1 or j < i:
            break
        текст = текст[:i] + текст[j + len(КОНЕЦ):]
        вырезано += 1
    return текст, вырезано


def собрать():
    здесь = pathlib.Path.cwd()
    публичная = здесь / "public"
    if публичная.exists():
        shutil.rmtree(публичная)
    публичная.mkdir()
    текст = (здесь / "dev_panel.py").read_text(encoding="utf-8")
    новый, вырезано = вырезать_админку(текст)
    (публичная / "dev_panel.py").write_text(новый, encoding="utf-8")
    compile(новый, "dev_panel.py", "exec")  # публичная панель обязана компилироваться
    для_копии = [и for и in копировать if (здесь / и).exists()]
    for имя in для_копии:
        shutil.copy2(здесь / имя, публичная / имя)
    if (здесь / "tools").exists():
        shutil.copytree(здесь / "tools", публичная / "tools",
                        ignore=shutil.ignore_patterns("__pycache__"))
    print("Готово: public/ собрана. Вырезано админ-блоков: %d. Скопировано: %s"
          % (вырезано, ", ".join(для_копии + ["dev_panel.py"])))
    if вырезано == 0:
        print("ВНИМАНИЕ: маркеры не найдены — публичная версия содержит весь код!")


if __name__ == "__main__":
    собрать()