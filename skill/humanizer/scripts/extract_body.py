"""Выгружает абзацы из .docx с номерами — чтобы выбрать основной текст и сделать файл для сканеров.

python3 extract_body.py работа.docx                       # список: P000 [стиль] слов | начало текста
python3 extract_body.py работа.docx --body 104-415 --txt body.txt
    → body.txt: непустые абзацы диапазона через пустую строку (вход для всех сканеров)
Номера P### совпадают с check.py и apply_edits.py (считаются только абзацы тела, без ячеек таблиц).
"""
import argparse
import docx


def paragraphs(path):
    d = docx.Document(path)
    return [docx.text.paragraph.Paragraph(el, d) for el in d.element.body.iterchildren() if el.tag.endswith('}p')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('docx')
    ap.add_argument('--body', help='диапазон абзацев, например 104-415')
    ap.add_argument('--txt', help='куда записать текст диапазона')
    a = ap.parse_args()
    ps = paragraphs(a.docx)
    if a.body and a.txt:
        lo, hi = (int(x) for x in a.body.split('-'))
        body = [p.text.strip() for p in ps[lo:hi + 1] if p.text.strip()]
        open(a.txt, 'w', encoding='utf-8').write('\n\n'.join(body) + '\n')
        print(f'{a.txt}: {len(body)} абзацев, {sum(len(t.split()) for t in body)} слов')
        return
    for i, p in enumerate(ps):
        t = p.text.strip()
        print(f'P{i:03d} [{p.style.name[:14]}] {len(t.split()):3d} | {t[:100]}')


if __name__ == '__main__':
    main()
