"""Сверка ссылок в квадратных скобках и чисел: python3 -I brackets.py исходник.docx правки.json"""
import json, re, sys, docx
o = [p.text for p in docx.Document(sys.argv[1]).paragraphs]
e = json.load(open(sys.argv[2]))
B = re.compile(r'\[[^\]]+\]')
bad = 0
for k, t in e.items():
    a = sorted(B.findall(o[int(k[1:])])); b = sorted(B.findall(t))
    if a != b:
        bad += 1; print(k, 'ССЫЛКИ: было', a, '\n      стало', b)
print('расхождений ссылок:', bad)
