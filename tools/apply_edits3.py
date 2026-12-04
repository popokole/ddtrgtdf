"""Как apply_edits2, но сохраняет внутренние гиперссылки ссылок [Автор, год, с. N] на список литературы.

python3 apply_edits3.py исходник.docx правки.json итог.docx [--inserts вставки.json] [--cells ячейки.json]
Ссылка в квадратных скобках оборачивается в w:hyperlink с тем же w:anchor, что у такой же ссылки в исходнике;
если точного совпадения нет — по началу «Автор(ы), год».
"""
import sys, json, copy, re, argparse
import docx
from docx.oxml.ns import qn

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
FORBID = {qn('w:drawing'), qn('w:pict'), qn('w:object'), qn('w:footnoteReference'), qn('w:endnoteReference'),
          qn('w:fldChar'), qn('w:instrText')}
CIT = re.compile(r'\[[^\[\]]+\]')

def body_p(d):
    return [el for el in d.element.body.iterchildren() if el.tag == qn('w:p')]

def link_map(d):
    exact, prefix = {}, {}
    for h in d.element.body.iter(qn('w:hyperlink')):
        a = h.get(qn('w:anchor'))
        if not a: continue
        t = ''.join(x.text or '' for x in h.iter(qn('w:t'))).strip()
        if t.startswith('[') and t.endswith(']'):
            exact.setdefault(t, a)
            m = re.match(r'\[(.+?\d{4})', t)
            if m: prefix.setdefault(m.group(1), a)
    return exact, prefix

def anchor_for(cit, exact, prefix):
    if cit in exact: return exact[cit]
    m = re.match(r'\[(.+?\d{4})', cit)
    return prefix.get(m.group(1)) if m else None

def set_text(p, text, exact, prefix):
    for el in p.iter():
        if el.tag in FORBID:
            raise ValueError('в абзаце есть поле, сноска или рисунок — правка вручную')
    runs = [r for r in p.iter(qn('w:r')) if any(c.tag == qn('w:t') for c in r)]
    if not runs: raise ValueError('нет текстовых run')
    # оформление обычного run и run в ссылке
    plain_rpr = None; link_rpr = None
    for r in runs:
        rp = r.find(qn('w:rPr'))
        if r.getparent().tag == qn('w:hyperlink'):
            link_rpr = link_rpr if link_rpr is not None else rp
        else:
            plain_rpr = plain_rpr if plain_rpr is not None else rp
    if plain_rpr is None: plain_rpr = link_rpr
    if link_rpr is None: link_rpr = plain_rpr
    lead_tab = any(c.tag == qn('w:tab') for c in list(runs[0])[:2])
    for ch in list(p):
        if ch.tag in (qn('w:r'), qn('w:hyperlink'), qn('w:proofErr')):
            p.remove(ch)
    def mk_run(t, rpr):
        r = p.makeelement(qn('w:r'), {})
        if rpr is not None: r.append(copy.deepcopy(rpr))
        te = r.makeelement(qn('w:t'), {}); te.text = t
        te.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve'); r.append(te)
        return r
    out = []
    if lead_tab:
        r = p.makeelement(qn('w:r'), {})
        if plain_rpr is not None: r.append(copy.deepcopy(plain_rpr))
        r.append(r.makeelement(qn('w:tab'), {})); out.append(r)
    pos = 0
    for m in CIT.finditer(text):
        if m.start() > pos: out.append(mk_run(text[pos:m.start()], plain_rpr))
        a = anchor_for(m.group(0), exact, prefix)
        if a:
            h = p.makeelement(qn('w:hyperlink'), {qn('w:anchor'): a})
            h.append(mk_run(m.group(0), link_rpr)); out.append(h)
        else:
            out.append(mk_run(m.group(0), plain_rpr))
        pos = m.end()
    if pos < len(text): out.append(mk_run(text[pos:], plain_rpr))
    for el in out: p.append(el)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('edits'); ap.add_argument('out')
    ap.add_argument('--inserts'); ap.add_argument('--cells')
    a = ap.parse_args()
    d = docx.Document(a.src)
    exact, prefix = link_map(d)
    ps = body_p(d)
    edits = json.load(open(a.edits))
    for pid, text in edits.items():
        set_text(ps[int(pid[1:])], text, exact, prefix)
    n = 0
    if a.inserts:
        for ins in json.load(open(a.inserts)):
            anchor = ps[int(ins['after'][1:])]
            model = ps[int(ins.get('style_from', ins['after'])[1:])]
            prev = anchor
            for text in ins['paragraphs']:
                new = copy.deepcopy(model)
                for tag in ('w:bookmarkStart', 'w:bookmarkEnd'):
                    for el in list(new.iter(qn(tag))): el.getparent().remove(el)
                for el in list(new.iter(qn('w14:paraId') if False else qn('w:p'))): pass
                set_text(new, text, exact, prefix)
                prev.addnext(new); prev = new; n += 1
    if a.cells:
        for c in json.load(open(a.cells)):
            cell = d.tables[c['table']].rows[c['row']].cells[c['col']]
            set_text(cell.paragraphs[0]._p, c['text'], {}, {})
    print('изменено абзацев:', len(edits), '| вставлено:', n)
    d.save(a.out); print('сохранено:', a.out)

if __name__ == '__main__':
    main()
