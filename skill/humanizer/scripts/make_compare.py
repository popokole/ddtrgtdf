"""Таблица «было → стало» по двум версиям .docx.

python3 -I make_compare.py было.docx стало.docx итог.docx [--title "Заголовок"]

Сравнивает абзацы двух файлов (difflib), в итог кладёт только изменённые и новые фрагменты:
слева текст из первого файла, справа из второго. Альбомная страница, Times New Roman 10.
"""
import argparse, difflib, docx
from docx.shared import Pt, Cm
from docx.enum.section import WD_ORIENT

ap = argparse.ArgumentParser()
ap.add_argument('old'); ap.add_argument('new'); ap.add_argument('out'); ap.add_argument('--title', default='Что изменено')
a = ap.parse_args()
A = [p.text for p in docx.Document(a.old).paragraphs]
B = [p.text for p in docx.Document(a.new).paragraphs]
pairs = []
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
    if op == 'equal': continue
    old = '\n\n'.join(x for x in A[i1:i2] if x.strip()); new = '\n\n'.join(x for x in B[j1:j2] if x.strip())
    if old.strip() != new.strip(): pairs.append((old or '— (новый текст)', new or '— (удалено)'))
d = docx.Document(); s = d.sections[0]
s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = s.page_height, s.page_width
for m in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'): setattr(s, m, Cm(1.5))
d.styles['Normal'].font.name = 'Times New Roman'; d.styles['Normal'].font.size = Pt(10)
d.add_heading(a.title, 1)
d.add_paragraph(f'Изменённых и новых фрагментов: {len(pairs)}.')
t = d.add_table(rows=1, cols=2); t.style = 'Table Grid'
t.rows[0].cells[0].text = 'Было'; t.rows[0].cells[1].text = 'Стало'
for o, n in pairs:
    r = t.add_row().cells; r[0].text = o; r[1].text = n
d.save(a.out); print('фрагментов:', len(pairs), '→', a.out)
