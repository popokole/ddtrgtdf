"""Вносит правки в .docx с сохранением оформления абзацев.

python3 apply_edits.py исходник.docx правки.json итог.docx [--disclosure раскрытие.json]

правки.json: {"P106": "новый текст", ...} — номера абзацев тела документа (как в check.py).
Новый текст ложится в первый run абзаца с его форматированием, остальные текстовые run удаляются.
раскрытие.json: {"after": "P466", "paragraphs": ["текст", ...]} — новые абзацы вставляются после
указанного, оформление копируется с него. Метаданные документа не меняются.
"""
import sys, json, copy, argparse
import docx
from docx.oxml.ns import qn

TEXTUAL = {qn('w:t'), qn('w:tab'), qn('w:br'), qn('w:cr'), qn('w:noBreakHyphen'), qn('w:softHyphen')}
KEEP_IN_RUN = {qn('w:drawing'), qn('w:pict'), qn('w:object'), qn('w:footnoteReference'),
               qn('w:endnoteReference'), qn('w:fldChar'), qn('w:instrText')}

def body_p_elements(d):
    return [el for el in d.element.body.iterchildren() if el.tag == qn('w:p')]

def set_text(p_el, text):
    runs = [r for r in p_el.iter(qn('w:r'))]
    text_runs = [r for r in runs if any(c.tag in TEXTUAL for c in r)]
    if not text_runs:
        raise ValueError('в абзаце нет текстовых run')
    for r in text_runs:
        if any(c.tag in KEEP_IN_RUN for c in r):
            raise ValueError('в абзаце есть поле, сноска или рисунок — правка вручную')
    first = text_runs[0]
    lead_tab = len(first) > 0 and any(c.tag == qn('w:tab') for c in list(first)[:2])
    for c in list(first):
        if c.tag != qn('w:rPr'):
            first.remove(c)
    if lead_tab:
        first.append(first.makeelement(qn('w:tab'), {}))
    t = first.makeelement(qn('w:t'), {})
    t.text = text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    first.append(t)
    for r in text_runs[1:]:
        r.getparent().remove(r)
    for pe in list(p_el.iter(qn('w:proofErr'))):
        pe.getparent().remove(pe)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('edits'); ap.add_argument('out')
    ap.add_argument('--disclosure')
    a = ap.parse_args()
    d = docx.Document(a.src)
    ps = body_p_elements(d)
    edits = json.load(open(a.edits))
    for pid, text in edits.items():
        i = int(pid[1:])
        set_text(ps[i], text)
    print('изменено абзацев:', len(edits))
    if a.disclosure:
        disc = json.load(open(a.disclosure))
        anchor = ps[int(disc['after'][1:])]
        prev = anchor
        for text in disc['paragraphs']:
            new = copy.deepcopy(anchor)
            set_text(new, text)
            prev.addnext(new)
            prev = new
        print('добавлено абзацев раскрытия:', len(disc['paragraphs']), 'после', disc['after'])
    d.save(a.out)
    print('сохранено:', a.out)

if __name__ == '__main__':
    main()
