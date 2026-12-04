"""Замеры правленых абзацев: сходство с исходником, ритм, части речи, привычки модели.

python3 -I measure.py исходник.docx правки.json [--prev прошлые_правки.json ...] [--ids P120,P121]

правки.json: {"P120": "новый текст абзаца", ...} — номера абзацев тела документа, как в check.py.
Флаги в выводе:
  СХОДСТВО  — по словам ближе 0,5 к исходнику или прошлой версии (перестройки мало);
  РИТМ      — разброс длин (CV) < 0,45, нет короткого (4–9 слов) или длинного (24+) предложения;
  15-23     — больше половины предложений в «коридоре модели» 15–23 слова;
  ВОПРОС, —ЭТО — риторический вопрос, определение через «— это»;
  ДЛИНА     — длина абзаца изменилась больше чем на 20 %.
В квадратных скобках — найденные привычки модели из списка MARK.
"""
import argparse, json, re, difflib, statistics as st
import docx, razdel, pymorphy3

ap = argparse.ArgumentParser()
ap.add_argument('orig'); ap.add_argument('edits'); ap.add_argument('--prev', nargs='*', default=[]); ap.add_argument('--ids', default='')
a = ap.parse_args()
M = pymorphy3.MorphAnalyzer()
o = {}
d = docx.Document(a.orig); i = 0
for el in d.element.body.iterchildren():
    if el.tag.endswith('}p'):
        o[f'P{i:03d}'] = docx.text.paragraph.Paragraph(el, d).text; i += 1
new = json.load(open(a.edits))
prev = [json.load(open(f)) for f in a.prev]
W = re.compile(r'[А-Яа-яЁёA-Za-z0-9]+(?:-[А-Яа-яЁёA-Za-z0-9]+)*')
CIT = re.compile(r'\[[^\[\]]+\]')
MARK = ['Таким образом', 'Кроме того', 'Более того', 'не только', 'играет', 'ключев', 'уникальн', 'демонстрир', 'способствует',
        'многогран', 'представляет собой', 'представляют собой', 'сам по себе', 'само по себе', 'сама по себе', 'сами по себе',
        'ещё не', 'не позволяет утверждать', 'следует рассматривать', 'Дело в том', 'Значит,', 'Получается', 'Начнём', 'Возьмём',
        'Допустим', 'Причина в', 'подчёркив', 'позволяет', 'является', 'являются', 'Иначе', 'парадигм', 'Итак', 'Подводя итог']
def sim(x, y):
    x, y = W.findall(CIT.sub('', x).lower()), W.findall(CIT.sub('', y).lower())
    return difflib.SequenceMatcher(None, x, y, autojunk=False).ratio()
def stats(t):
    L = [len(W.findall(s.text)) for s in razdel.sentenize(t) if W.search(s.text)]
    ws = W.findall(t); pos = [M.parse(w.lower())[0].tag.POS for w in ws]; n = len(ws) or 1
    share = lambda *P: round(100 * sum(p in P for p in pos) / n, 1)
    cv = st.pstdev(L) / st.mean(L) if len(L) > 1 else 0
    return L, round(cv, 2), share('VERB', 'INFN', 'GRND'), share('ADJF', 'ADJS'), share('PRTF', 'PRTS'), len(ws)
keys = [k for k in a.ids.split(',') if k] or list(new)
bad = 0
for k in keys:
    t = new[k]; src = o.get(k, '')
    L, cv, vb, adj, prt, n = stats(t)
    sims = [sim(t, src)] + [sim(t, p[k]) for p in prev if k in p]
    flags = []
    if max(sims) > 0.5: flags.append('СХОДСТВО')
    if len(L) >= 3 and (cv < 0.45 or not any(4 <= x <= 9 for x in L) or not any(x >= 24 for x in L)): flags.append('РИТМ')
    if len(L) >= 3 and sum(15 <= x <= 23 for x in L) / len(L) > 0.5: flags.append('15-23')
    if '?' in t: flags.append('ВОПРОС')
    if re.search(r'\s—\sэто\s', t): flags.append('—ЭТО')
    n0 = len(W.findall(src))
    if n0 and abs(n - n0) / n0 > 0.2: flags.append(f'ДЛИНА {n0}->{n}')
    mk = [x for x in MARK if x in t]
    if flags or mk: bad += 1
    print(f'{k:7} сходство {"/".join(f"{x:.2f}" for x in sims)} | {L} CV {cv} | глаг {vb} прил {adj} прич {prt} | {" ".join(flags)} {mk if mk else ""}')
print('с замечаниями:', bad, 'из', len(keys))
