"""Прогоняет все сканеры по одному или нескольким текстам и печатает сводную таблицу.

python3 run_all.py --repos ./repos исходник.txt правка.txt [правка2.txt]
python3 run_all.py --repos ./repos --domate исходник.md правка.md   # + оценка aiw-ru под «Думейт» по .md

Тексты — обычный .txt (абзацы через пустую строку, см. extract_body.py).
Для --domate нужны .md из pandoc (pandoc работа.docx -t gfm --wrap=none -o работа.md);
если рядом лежит .aiw-ru.json с калибровкой, aiw-ru подхватит его сам.
Сторонние скрипты запускаются с -I (или -s для ilyautov, которому нужны соседние модули).
"""
import argparse, json, re, subprocess, statistics, collections, os, sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def rhythm(path):
    import razdel
    W = re.compile(r'[А-Яа-яЁёA-Za-z0-9]+(?:[-–][А-Яа-яЁёA-Za-z0-9]+)*')
    paras = [p for p in open(path, encoding='utf-8').read().split('\n\n') if p.strip()]
    cvs, means = [], []
    for p in paras:
        x = [len(W.findall(s.text)) for s in razdel.sentenize(p) if W.search(s.text)]
        if len(x) >= 2:
            cvs.append(statistics.pstdev(x) / statistics.mean(x)); means.append(statistics.mean(x))
    if not cvs:
        return '—', '—'
    return f'{statistics.median(cvs):.2f}', f'{sum(15 <= m <= 23 for m in means) / len(means):.2f}'


def measure(path, R):
    r = {}
    out = run(['python3', '-I', f'{R}/uniqaiapp_deslop-ru/scripts/deslop.py', 'check', path])
    m = re.search(r'(\d+)/100', out); r['deslop, меньше лучше'] = f'{m.group(1)}/100' if m else '?'
    out = run(['python3', '-s', f'{R}/ilyautov_humanizer-ru/skills/humanizer-ru/scripts/scan.py', path, '--genre', 'academic'])
    m = re.search(r'ЧИСТОТА: (?:было \d+, стало )?(\d+)', out); r['ilyautov «чистота», больше лучше'] = m.group(1) if m else '?'
    out = run(['python3', '-I', f'{R}/Vladimir-Human_humanizer-ru/skills/humanizer-ru/scripts/lint_style.py', path])
    m = re.search(r'балл ([\d.]+)', out); r['Vladimir lint_style, меньше лучше'] = m.group(1) if m else '?'
    out = run(['python3', '-I', f'{R}/smixs_humanizer-ru/scripts/lint.py', path])
    m = re.search(r'severity (\d+)', out); r['smixs severity, меньше лучше'] = m.group(1) if m else '?'
    out = run(['node', f'{R}/tuwulalo_ai-slop-cleaner-en-ru/autotest/autotest.mjs', 'score', path])
    m = re.search(r'AI-likeness=(\d+)/100', out); r['tuwulalo AI-likeness, меньше лучше'] = f'{m.group(1)}/100' if m else '?'
    out = run(['aiw-ru', 'scan', path])
    m = re.search(r'Оценка\s+(\d+)/100', out); r['aiw-ru scan, меньше лучше'] = f'{m.group(1)}/100' if m else '?'
    cv, peak = rhythm(path)
    r['ритм: медиана CV длины предложений в абзаце (цель ≥ 0,5)'] = cv
    r['ритм: доля абзацев со средней длиной 15–23 слова'] = peak
    return r


def domate(md):
    out = run(['aiw-ru', 'antiplagiat', md, '--system', 'domate', '--context', 'vak', '--json'])
    try:
        j = json.loads(out)
    except json.JSONDecodeError:
        return {'aiw-ru под «Думейт»': 'ошибка'}
    z = collections.Counter(f['zone'] for f in j['fragments'])
    return {'aiw-ru под «Думейт»: доля ИИ (приближение)': f"{j['aiShare']} %",
            'aiw-ru под «Думейт»: красных фрагментов': str(z['red'])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--repos', default='./repos')
    ap.add_argument('--domate', action='store_true', help='файлы — .md; считать оценку aiw-ru под «Думейт»')
    a = ap.parse_args()
    cols = {}
    for f in a.files:
        cols[os.path.basename(f)] = domate(f) if a.domate else measure(f, a.repos)
    keys = list(next(iter(cols.values())))
    w = max(len(k) for k in keys)
    print(f"{'показатель':{w}s} " + ' '.join(f'{c[:14]:>14s}' for c in cols))
    for k in keys:
        print(f'{k:{w}s} ' + ' '.join(f'{cols[c].get(k, "?"):>14s}' for c in cols))


if __name__ == '__main__':
    sys.exit(main())
