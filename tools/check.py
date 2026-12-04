"""Сверка фактов и замер признаков для правок ВКР.

python3 check.py исходник.docx правки.json [--ids P106,P107] [--quiet]

правки.json: {"P106": "новый текст абзаца", ...}
Для каждого абзаца сравнивает исходный и новый текст:
  ОШИБКА — пропало или появилось число, ссылка [N], название в кавычках, латинский термин;
           появилось новое числительное словом;
  ПРОВЕРЬ — стало меньше отрицаний, оговорок («может», «если», «как правило»…), пропало имя,
           стало больше абсолютных слов («всегда», «все», «полностью»…).
Затем печатает признаки шаблонного письма и ритм до/после по правленым абзацам.
"""
import sys, re, json, argparse, statistics
import docx
import pymorphy3, razdel

M = pymorphy3.MorphAnalyzer()

def body_paragraphs(path):
    d = docx.Document(path)
    out = {}
    i = 0
    for el in d.element.body.iterchildren():
        if el.tag.endswith('}p'):
            out[f'P{i:03d}'] = docx.text.paragraph.Paragraph(el, d).text
            i += 1
    return out

WORD = re.compile(r'[А-Яа-яЁёA-Za-z]+(?:-[А-Яа-яЁёA-Za-z]+)*')

def lemmas(text):
    return [M.parse(w.lower())[0].normal_form for w in WORD.findall(text)]

def numbers(text):
    t = text.replace(' ', ' ')
    # 170 100 / 1 065 000 / 2 085,90 / 42,8 / 3–5 / 309-ЭС19-6372
    found = re.findall(r'\d{1,3}(?:[ ]\d{3})+(?:,\d+)?|\d+(?:,\d+)?', t)
    return sorted(x.replace(' ', '') for x in found)

def refs(text):
    return sorted(re.sub(r'\s', '', r) for r in re.findall(r'\[[^\]]*\d[^\]]*\]', text))

def quoted(text):
    return sorted(re.findall(r'«([^»]+)»', text))

def latin(text):
    return sorted(re.findall(r'[A-Za-z][A-Za-z0-9]*(?:[-–][A-Za-z0-9]+)*', text))

def names(text):
    """Слова с заглавной буквы не в начале предложения (имена, топонимы, организации)."""
    res = []
    for s in razdel.sentenize(text):
        ws = WORD.findall(s.text)
        for w in ws[1:]:
            if w[0].isupper() and not w.isupper() and re.match('[А-ЯЁ]', w):
                res.append(M.parse(w)[0].normal_form)
    # инициалы с фамилией: «Й. Шумпетер», «А. Остервальдера»
    for m in re.finditer(r'(?:[А-ЯЁ]\.\s?){1,2}([А-ЯЁ][а-яё]+)', text):
        res.append(M.parse(m.group(1))[0].normal_form)
    return sorted(set(res))

ORD_OR_NUM = {'NUMR'}
NUM_LEMMAS = {'один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять', 'десять',
              'одиннадцать', 'двенадцать', 'двадцать', 'тридцать', 'сорок', 'сто', 'полтора',
              'первый', 'второй', 'третий', 'четвёртый', 'четвертый', 'пятый', 'шестой',
              'дважды', 'трижды', 'двойной', 'тройной', 'двое', 'трое', 'четверо', 'половина', 'пара', 'оба'}

def numeral_words(text):
    out = []
    for w in WORD.findall(text):
        p = M.parse(w.lower())[0]
        if p.normal_form in NUM_LEMMAS or 'NUMR' in p.tag:
            out.append(p.normal_form)
    return sorted(out)

NEG = re.compile(r'(?<![А-Яа-яЁё])(не|ни|нет|нельзя|без|никак\w*|ничего|ничем|никто|никого|нечего|невозможн\w*)(?![А-Яа-яЁё])', re.I)
HEDGES = {
    'мочь/можно': re.compile(r'(?<![А-Яа-яЁё])(мож\w+|могут|мог\w*|можно|возможн\w*)(?![А-Яа-яЁё])', re.I),
    'если/при условии': re.compile(r'(?<![А-Яа-яЁё])(если|при условии|когда)(?![А-Яа-яЁё])', re.I),
    'как правило/обычно/часто/иногда': re.compile(r'как правило|(?<![А-Яа-яЁё])(обычно|часто|нередко|иногда|порой)(?![А-Яа-яЁё])', re.I),
    'около/примерно/ориентировочно': re.compile(r'(?<![А-Яа-яЁё])(около|примерно|ориентировочно|приблизительно|почти)(?![А-Яа-яЁё])', re.I),
    'условно/допущение/предположение': re.compile(r'(?<![А-Яа-яЁё])(условн\w*|допущ\w*|допуст\w*|предполаг\w*|предположен\w*|гипотез\w*|сценар\w*)(?![А-Яа-яЁё])', re.I),
    'лишь/только': re.compile(r'(?<![А-Яа-яЁё])(лишь|только)(?![А-Яа-яЁё])', re.I),
}
ABS = re.compile(r'(?<![А-Яа-яЁё])(всегда|никогда|любой|любая|любое|любые|полностью|целиком|обязательно|неизбежно|гарантир\w*|всех|все|всё|весь|вся)(?![А-Яа-яЁё])', re.I)

def multiset_diff(a, b):
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    return sorted((ca - cb).elements()), sorted((cb - ca).elements())

TABREF = re.compile(r'(?:табл\.|[Тт]аблиц[аеуыи]й?)\s*\d+(?:\s*[–-]\s*\d+)?(?:\s*(?:,|и)\s*\d+)*')
SECREF = re.compile(r'(?:п\.|[Пп]ункт\w*|[Рр]аздел\w*|[Пп]араграф\w*|[Гг]лав[аеуыи]\w*)\s*\d+(?:\.\d+)*|(?:[Пп]ерв|[Вв]тор|[Тт]рет)\w+\s+глав\w*')

def compare(pid, old, new):
    errs, warns = [], []
    added_tabs = [t for t in TABREF.findall(new) if t not in TABREF.findall(old)]
    if added_tabs: warns.append(f'добавлена ссылка на таблицу: {added_tabs} — сверь номер')
    added_secs = [t for t in SECREF.findall(new) if t not in SECREF.findall(old)]
    if added_secs: warns.append(f'добавлена ссылка на раздел: {added_secs} — сверь, что там это есть')
    CODE = re.compile(r'А\d\d(?:\s*[–-]\s*А\d\d)?')
    added_codes = [t for t in CODE.findall(new) if t not in CODE.findall(old)]
    if added_codes: warns.append(f'добавлен код примера: {added_codes} — сверь с главой 2')
    old, new = CODE.sub('А-код', old), CODE.sub('А-код', new)
    old_n = SECREF.sub('разд.', TABREF.sub('табл.', old)); new_n = SECREF.sub('разд.', TABREF.sub('табл.', new))
    old, new = old_n, new_n
    for label, fn, a, b in [('число', numbers, old_n, new_n), ('ссылка', refs, old, new), ('название «»', quoted, old, new), ('латиница', latin, old, new)]:
        lost, added = multiset_diff(fn(a), fn(b))
        if lost: errs.append(f'{label}: пропало {lost}')
        if added: errs.append(f'{label}: появилось {added}')
    lost, added = multiset_diff(numeral_words(old), numeral_words(new))
    if added: errs.append(f'новые числительные словом: {added}')
    if lost: warns.append(f'пропали числительные словом: {lost}')
    nl = set(names(old)) - set(names(new)) - set(lemmas(new))
    if nl: warns.append(f'имя/название не найдено: {sorted(nl)}')
    no, nn = len(NEG.findall(old)), len(NEG.findall(new))
    if nn < no: warns.append(f'отрицаний меньше: {no} → {nn}')
    for k, rx in HEDGES.items():
        a, b = len(rx.findall(old)), len(rx.findall(new))
        if b < a: warns.append(f'оговорок «{k}» меньше: {a} → {b}')
    a, b = len(ABS.findall(old)), len(ABS.findall(new))
    if b > a: warns.append(f'абсолютных слов больше: {a} → {b} ({ABS.findall(new)})')
    lo, ln = len(WORD.findall(old)), len(WORD.findall(new))
    if lo and abs(ln - lo) / lo > 0.30: warns.append(f'длина изменилась сильно: {lo} → {ln} слов')
    return errs, warns

# ---------- признаки шаблонного письма ----------
SIGNS = [
    ('корректирующая рамка', r'сам[аоы]? по себе|сама по себе|ещё не (доказыва|означа|позволя|дает|даёт|говорит|показыва|решает)\w*|не позволя\w+ (утверждать|судить|сделать вывод)|нельзя (заключить|утверждать)|не всегда означа\w+|следует рассматривать как|не следует путать'),
    ('отрицательный параллелизм', r'не просто\b|не только\b|скорее\s.+?,\s?чем\b|, а не\b'),
    ('мораль/итоговая связка', r'(?:^|[.!?]\s)(Таким образом|В целом|Подводя итог|Итак|В итоге|Исходя из этого)\b'),
    ('связка-паразит', r'(?:^|[.!?]\s)(Кроме того|Помимо этого|Также|В свою очередь|Более того|При этом)\b'),
    ('канцелярит', r'(?<![А-Яа-яЁё])(является|являются|являлся|данн(ый|ая|ое|ые|ого|ой|ую|ым|ых)|осуществля\w+|а именно|представля\w+ собой)(?![А-Яа-яЁё])'),
    ('«позволяет»', r'(?<![А-Яа-яЁё])позвол\w+'),
    ('ИИ-словарь', r'(?<![А-Яа-яЁё])(ключев\w+|важнейш\w+|решающ\w+|демонстрир\w+|подчеркива\w+|способству\w+|многогранн\w+|ландшафт\w*|тщательн\w+|уникальн\w+|интегративн\w+|ипостас\w+|фундаментальн\w+|синерг\w+|экосистем\w+)'),
    ('двоеточие в прозе', r'[а-яё»)]:\s[а-яё]'),
]

def sentences(text):
    return [s.text for s in razdel.sentenize(text) if WORD.search(s.text)]

def scan(texts):
    hits = {k: 0 for k, _ in SIGNS}
    lens = []
    for t in texts:
        for k, rx in SIGNS:
            hits[k] += len(re.findall(rx, t, flags=re.M))
        lens += [len(WORD.findall(s)) for s in sentences(t)]
    n = len(lens)
    mid = sum(1 for x in lens if 8 <= x <= 20) / n if n else 0
    cv = statistics.pstdev(lens) / statistics.mean(lens) if n > 1 else 0
    return hits, n, mid, cv, (statistics.mean(lens) if n else 0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('docx'); ap.add_argument('edits')
    ap.add_argument('--ids', default=''); ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    orig = body_paragraphs(a.docx)
    edits = json.load(open(a.edits))
    ids = [x for x in a.ids.split(',') if x] or list(edits)
    nerr = nwarn = 0
    for pid in ids:
        if pid not in orig:
            print(f'{pid}: нет такого абзаца'); nerr += 1; continue
        errs, warns = compare(pid, orig[pid], edits[pid])
        nerr += len(errs); nwarn += len(warns)
        if errs or (warns and not a.quiet):
            print(f'— {pid}')
            for e in errs: print(f'   ОШИБКА  {e}')
            for w in warns: print(f'   проверь {w}')
    print(f'\nабзацев: {len(ids)}; ошибок сверки: {nerr}; предупреждений: {nwarn}')
    b = scan([orig[i] for i in ids]); c = scan([edits[i] for i in ids])
    print('\nпризнак                      до   после')
    for k, _ in SIGNS: print(f'{k:27s} {b[0][k]:4d} {c[0][k]:6d}')
    print(f'{"предложений":27s} {b[1]:4d} {c[1]:6d}')
    print(f'{"доля 8–20 слов":27s} {b[2]:4.2f} {c[2]:6.2f}')
    print(f'{"CV длины предложений":27s} {b[3]:4.2f} {c[3]:6.2f}')
    print(f'{"средняя длина":27s} {b[4]:4.1f} {c[4]:6.1f}')
    wo = sum(len(WORD.findall(orig[i])) for i in ids); wn = sum(len(WORD.findall(edits[i])) for i in ids)
    print(f'{"слов":27s} {wo:4d} {wn:6d}')

if __name__ == '__main__':
    main()
