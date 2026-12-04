"""Переносит цвета выделения из отчёта Думейта (marks.json) на абзацы .docx.
Вывод: JSON со списком абзацев {id, text, n, R, O, Y, segs} (id: 'P123' или 'T5.r2.c1.p0')."""
import sys, json, re, difflib, docx
from docx.oxml.ns import qn

def norm(w):
    w = w.lower().replace('ё', 'е')
    w = re.sub(r'[^\w%]+', '', w)
    return w

def units(path):
    d = docx.Document(path)
    out = []; pi = 0; ti = 0
    for el in d.element.body.iterchildren():
        tag = el.tag.split('}')[1]
        if tag == 'p':
            p = docx.text.paragraph.Paragraph(el, d)
            out.append((f'P{pi:03d}', p.text)); pi += 1
        elif tag == 'tbl':
            t = docx.table.Table(el, d)
            seen = set()
            for r, row in enumerate(t.rows):
                for c, cell in enumerate(row.cells):
                    if id(cell._tc) in seen: continue
                    seen.add(id(cell._tc))
                    for k, p in enumerate(cell.paragraphs):
                        out.append((f'T{ti}.r{r}.c{c}.p{k}', p.text))
            ti += 1
    return out

def main(docx_path, marks_path, out_path):
    us = units(docx_path)
    dw = []  # (unit_idx, word_raw, norm)
    for ui, (uid, txt) in enumerate(us):
        for w in txt.split():
            n = norm(w)
            if n: dw.append((ui, w, n))
    marks = json.load(open(marks_path))
    pw = [(m['w'], norm(m['w']), m['c'], m['p']) for m in marks]
    pw = [x for x in pw if x[1]]
    a = [x[2] for x in dw]; b = [x[1] for x in pw]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    lab = [None] * len(dw); page = [None] * len(dw)
    matched = 0
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            lab[blk.a + k] = pw[blk.b + k][2]; page[blk.a + k] = pw[blk.b + k][3]
            matched += 1
    print('docx words', len(dw), 'pdf words', len(pw), 'matched', matched, file=sys.stderr)
    res = []
    for ui, (uid, txt) in enumerate(us):
        idx = [i for i, x in enumerate(dw) if x[0] == ui]
        if not idx: continue
        cnt = {'R': 0, 'O': 0, 'Y': 0, '': 0, None: 0}
        segs = []; cur = None
        for i in idx:
            c = lab[i]; cnt[c] += 1
            if cur and cur[0] == c: cur[1].append(dw[i][1])
            else:
                cur = [c, [dw[i][1]]]; segs.append(cur)
        pages = sorted({page[i] for i in idx if page[i]})
        res.append({'id': uid, 'text': txt, 'n': len(idx), 'R': cnt['R'], 'O': cnt['O'], 'Y': cnt['Y'],
                    'none': cnt[''], 'unmatched': cnt[None], 'pages': pages,
                    'segs': [[c or ('?' if c is None else ''), ' '.join(ws)] for c, ws in segs]})
    json.dump(res, open(out_path, 'w'), ensure_ascii=False, indent=0)

main(*sys.argv[1:4])
