"""Достаёт из отчёта Думейта слова с цветом выделения: R (красный), O (оранжевый), Y (жёлтый), '' (нет)."""
import sys, json, pymupdf as fitz
COL = {(0.894, 0.02, 0.267): 'R', (0.969, 0.494, 0.173): 'O', (0.961, 0.773, 0.047): 'Y'}
def main(pdf, out):
    doc = fitz.open(pdf)
    words_out = []
    for p in doc:
        rects = []
        for d in p.get_drawings():
            f = d.get('fill')
            if not f: continue
            key = tuple(round(x, 3) for x in f)
            if key in COL:
                rects.append((fitz.Rect(d['rect']), COL[key]))
        for w in p.get_text('words', sort=False):
            x0, y0, x1, y1, txt, b, l, n = w
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            lab = ''
            for r, c in rects:
                if r.x0 - 1 <= cx <= r.x1 + 1 and r.y0 - 1 <= cy <= r.y1 + 1:
                    lab = c; break
            words_out.append({'p': p.number + 1, 'b': b, 'l': l, 'w': txt, 'c': lab})
    json.dump(words_out, open(out, 'w'), ensure_ascii=False)
    import collections
    print('words', len(words_out), collections.Counter(w['c'] for w in words_out))
main(sys.argv[1], sys.argv[2])
