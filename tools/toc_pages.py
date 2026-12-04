"""Страницы заголовков по PDF (LibreOffice) и номера в содержании .docx.
python3 -I toc_pages.py файл.docx файл.pdf [--write итог.docx --offset -1]"""
import sys, re, argparse, docx, pymupdf
from docx.oxml.ns import qn
ap = argparse.ArgumentParser(); ap.add_argument('docx'); ap.add_argument('pdf'); ap.add_argument('--write'); ap.add_argument('--offset', type=int, default=-1)
a = ap.parse_args()
d = docx.Document(a.docx)
toc = [p for p in d.paragraphs if p.style.name.lower().startswith('toc')]
pdf = pymupdf.open(a.pdf)
pages = [[l.strip() for l in pg.get_text().splitlines() if l.strip()] for pg in pdf]
toc_last = max(i for i, ls in enumerate(pages) if any('СОДЕРЖАНИЕ' == l for l in ls))
def norm(s): return re.sub(r'\s+', ' ', s.replace('ё', 'е')).strip().lower()
res = []
start = toc_last + 1
for p in toc:
    title = p.text.split('\t')[0].strip(); cached = p.text.split('\t')[-1].strip()
    key = norm(title)[:40]
    found = None
    for i in range(start, len(pages)):
        joined = norm(' '.join(pages[i]))
        if key in joined:
            found = i + 1; break
    if found: start = found - 1
    res.append((p, title, cached, found))
    print(f'{title[:60]:60s} в содержании {cached:>4s} | LibreOffice {found} → {found + a.offset if found else "?"}')
if a.write:
    for p, title, cached, found in res:
        if not found: continue
        new = str(found + a.offset)
        # кэш поля PAGEREF: w:t после fldChar separate
        sep = False; done = False
        for el in p._p.iter():
            if el.tag == qn('w:fldChar') and el.get(qn('w:fldCharType')) == 'separate': sep = True; continue
            if el.tag == qn('w:fldChar') and el.get(qn('w:fldCharType')) == 'end' and sep: break
            if sep and el.tag == qn('w:t') and el.text and el.text.strip().isdigit() and not done:
                el.text = new; done = True
            elif sep and el.tag == qn('w:t') and done and el.text and el.text.strip().isdigit():
                el.text = ''
    d.save(a.write); print('сохранено:', a.write)
