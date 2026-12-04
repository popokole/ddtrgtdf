# Скрипты

Python 3, библиотеки: `python-docx`, `pymupdf`, `pymorphy3`, `razdel`; для страниц нужен LibreOffice. Запускайте с `python3 -I` и полными путями к файлам.

```bash
pip install python-docx pymupdf pymorphy3 razdel
```

| Скрипт | Что делает | Пример |
|---|---|---|
| `extract_body.py` | Абзацы .docx с номерами `P###` и основной текст (от введения до заключения) | `python3 -I extract_body.py работа.docx` |
| `pdf_marks.py` | Достаёт из PDF-отчёта «Думейта» слова с цветом выделения: `R` красный, `O` оранжевый, `Y` жёлтый | `python3 -I pdf_marks.py отчёт.pdf marks.json` |
| `map_marks.py` | Переносит цвета отчёта на абзацы и ячейки таблиц .docx | `python3 -I map_marks.py работа.docx marks.json para_marks.json` |
| `check.py` | Замок фактов: числа, ссылки, «ёлочки», латиница, новые числительные словом, отрицания, оговорки, имена; плюс признаки шаблонного письма до/после | `python3 -I check.py исходник.docx правки.json --quiet` |
| `brackets.py` | Сверка ссылок в квадратных скобках | `python3 -I brackets.py исходник.docx правки.json` |
| `measure.py` | Замеры правленых абзацев: сходство с исходником и прошлыми версиями, ритм (CV длин, коридор 15–23 слова), доли глаголов, прилагательных и причастий, привычки модели | `python3 -I measure.py исходник.docx правки.json --prev прошлые.json` |
| `apply_edits3.py` | Сборка .docx: новый текст в первый run абзаца с его оформлением; сохраняет гиперссылки `[Автор, год, с. N]` на список литературы; вставка новых абзацев и правка ячеек | `python3 -I apply_edits3.py исходник.docx правки.json итог.docx --inserts вставки.json --cells ячейки.json` |
| `toc_pages.py` | Номера страниц заголовков по PDF из LibreOffice и запись их в содержание | `python3 -I toc_pages.py итог.docx итог.pdf --write итог_toc.docx --offset -1` |
| `make_compare.py` | Таблица «было → стало» по двум версиям .docx | `python3 -I make_compare.py было.docx стало.docx сравнение.docx` |
| `run_all.py` | Все сторонние сканеры одной таблицей (deslop, ilyautov, Vladimir, smixs, tuwulalo, aiw-ru) | `python3 -I run_all.py --repos ../third_party до.txt после.txt` |
| `setup_tools.sh` | Свежие копии сторонних репозиториев с GitHub | `bash setup_tools.sh ./repos` |

## Форматы

`правки.json` — `{"P123": "новый текст абзаца", ...}`. Номер — порядковый номер абзаца в теле документа (как выводит `extract_body.py`).

`вставки.json` — `[{"after": "P148", "style_from": "P148", "paragraphs": ["текст", ...]}]`.

`ячейки.json` — `[{"table": 5, "row": 2, "col": 1, "text": "..."}]`.

## Страницы
LibreOffice и Word считают страницы чуть по-разному. Подберите `--offset` один раз: сравните номера, которые Word показывает в содержании, с номерами LibreOffice для той же версии. В одной из наших работ разница была −1, в другой 0.

```bash
soffice --headless --convert-to pdf итог.docx
```
