"""The Transparency tab: check a government's answers to the questionnaire (governments/<id>/transparency.json) and write them
as page data. Nothing is written when a missing or partial record lacks the one gap that explains it, or a view claims more than it shows.
Run: python3 -I build/transparency.py us-va      (build_v3.py does this too)"""
import json, re, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build')]
import government as G  # noqa: E402

HAVE = {'file', 'pages', 'choice'}
STATUS = HAVE | {'partial', 'not-found', 'unreachable', 'not-recorded', 'not-kept'}
MISSING = {'not-found', 'unreachable', 'not-recorded', 'not-kept'}
VIEW = {'complete', 'some', 'not-built', 'blocked'}
PAGES = {'money', 'politicians', 'topics', 'committees', 'laws'}
HOW = {'bulk', 'pages'}  # a file for all of it, or web pages and PDFs that need scraping
WHOSE = {'government', 'ours', 'outlets'}


def problems(d):
    """Every reason not to publish these answers."""
    items = [i for g in d['groups'] for i in g['items']]
    ids, told = [i['id'] for i in items], [i for g in d['gaps'] for i in g['items']]
    short = {i['id'] for i in items if i['status'] not in HAVE}
    shown = [*items, *d.get('labels', [])]
    views, status = [v for g in d['views'] for v in g['items']], {i['id']: i['status'] for i in items}
    return [
        *(f"{i['id']}: part of {i['in']}, so that must be a record with pages, and this one must have none" for i in items if 'in' in i and (i.get('pages') or not any(x['id'] == i['in'] and x.get('pages') for x in items))),
        *(f'{i}: listed twice' for i in {x for x in ids if ids.count(x) > 1}),
        *(f"{i['id']}: unknown status {i['status']}" for i in items if i['status'] not in STATUS),
        *(f"{i['id']}: partial, but no note says how" for i in items if i['status'] == 'partial' and not i.get('note')),
        *(f"{i['id']}: no answer or no source" for i in items if not i['answer'] or not i['sources']),
        *(f"{i['id']}: bad address {u}" for i in items for _, u in i['sources'] if not re.match(r'https?://[^\s]+$', u)),
        *(f'{i}: needs exactly one gap, has {told.count(i)}' for i in sorted(short) if told.count(i) != 1),
        *(f'{i}: a gap names it, but it is not missing' for i in told if i not in short),
        *(f"{i['id']}: unknown page {p}" for i in shown for p in i.get('pages', []) if p not in PAGES),
        *(f"{i['id']}: {k} must be two years in order" for i in shown for k in ('here', 'state') if k in i and not (len(i[k]) == 2 and i[k][0] <= i[k][1])),
        *(f"{p['text']}: a # needs numbers by year, years two in order, a count we know" for p in parts(d) if ('#' in p['text']) != ('by' in p or 'count' in p) or p.get('count', 'unplaced') not in BY_YEAR or ('years' in p and not p['years'][0] <= p['years'][1])),
        *(f"{i['id']}: {u} starts a download, link to the page that offers it" for i in items for _, u in i.get('sources', []) if re.search(r'\.(csv|zip|xlsx?)$', u, re.I)),
        *(f"{i['id']}: access is closed, and says why" for i in items if 'access' in i and not (i['access'][0] == 'closed' and i['access'][1])),
        *(f"{i['id']}: provided says how it is published, bulk or pages, with years in order if any" for i in items if (i.get('pages') and i['status'] not in MISSING and not i.get('provided')) or any(p[0] not in HOW or len(p) > 1 and not p[1][0] <= p[1][1] for p in i.get('provided', []))),
        *(f"{i['id']}: on a page and partial, but nothing says what is missing" for i in items if i.get('pages') and i['status'] == 'partial' and not i.get('short')),
        *(f"{g['title']}: whose gap?" for g in d['gaps'] if g['whose'] not in WHOSE),
        *(f"{v['id']}: unknown status {v['status']}" for v in views if v['status'] not in VIEW),
        *(f"{v['id']}: needs {n}, which is not a record" for v in views for n in v['needs'] if n not in status),
        *(f"{v['id']}: say what is missing, or call it complete" for v in views if (v['status'] == 'complete') == bool(v.get('missing'))),
        *(f"{v['id']}: complete, but not every published year is loaded" for v in views if v['status'] == 'complete' and v.get('published') != v.get('loaded')),
        *(f"{v['id']}: blocked must mean a record it needs is missing" for v in views if (v['status'] == 'blocked') != any(status.get(n) in MISSING for n in v['needs'])),
    ]


def counted(bills, topics):
    """What {bills}, {placed}, {unplaced}, {routine} and {topics} stand for in the answers, so those numbers follow the data. bills: the rows of v3-bills.json."""
    routine, placed = sum(b[12] is not None for b in bills), sum(bool(b[6]) for b in bills)
    return {k: f'{n:,}' for k, n in dict(bills=len(bills), placed=placed, routine=routine, unplaced=len(bills) - placed - routine, topics=topics).items()}


BY_YEAR = {  # what a `short` that names a `count` stands for: (year, missing) or (year, missing, total) a row
    'unplaced': "SELECT substr(session,1,4), COUNT(*) FROM bill b WHERE jurisdiction=? AND NOT EXISTS (SELECT 1 FROM assignment WHERE bill_id=b.id) AND NOT EXISTS (SELECT 1 FROM bill_routine WHERE bill_id=b.id) GROUP BY 1",
    'no-committee': "SELECT substr(session,1,4), COUNT(*) FROM bill b WHERE jurisdiction=? AND NOT EXISTS (SELECT 1 FROM bill_committee WHERE bill_id=b.id) GROUP BY 1",
    'unlabelled-gifts': "SELECT substr(date,1,4), SUM(CASE WHEN i.funder_id IS NULL THEN amount ELSE 0 END), SUM(amount) FROM contribution c JOIN funder f ON f.id=c.funder_id LEFT JOIN funder_industry i ON i.funder_id=f.id WHERE c.jurisdiction=? AND f.kind<>'individual' AND amount>0 GROUP BY 1",
    'unlabelled-spending': "SELECT substr(date,1,4), SUM(CASE WHEN COALESCE(category,'') IN ('','unclear') THEN amount ELSE 0 END), SUM(amount) FROM payment WHERE jurisdiction=? AND amount>0 GROUP BY 1",
}


def parts(d):
    return [p for i in [i for g in d['groups'] for i in g['items']] + d.get('labels', []) if isinstance(i.get('short'), list) for p in i['short']]


def count_years(d, gov, db):
    """Put the numbers for each year in place of every `count`, so they follow the data."""
    for p in parts(d):
        if name := p.pop('count', None):
            rows = db.execute(BY_YEAR[name], (G.PREFIX,)).fetchall()
            p['by'] = {r[0]: round(r[1]) for r in rows}
            if name.startswith('unlabelled'):
                p['of'] = {r[0]: round(r[2]) for r in rows}
            if not rows:
                sys.exit(f'transparency.json: nothing to count {name} from')


def write(gov):
    text, data = (ROOT / f'governments/{gov}/transparency.json').read_text(encoding='utf-8'), ROOT / f'app/static/data/{gov}'
    if (data / 'v3-bills.json').exists():
        now = counted(json.loads((data / 'v3-bills.json').read_text(encoding='utf-8')), len(json.loads((data / 'topics.json').read_text(encoding='utf-8'))['topics']))
        text = re.sub(r'\{(' + '|'.join(now) + r')\}', lambda m: now[m[1]], text)
    if left := re.search(r'\{[a-z]+\}', text):
        sys.exit(f'transparency.json: nothing to count {left[0]} from')
    d = json.loads(text)
    if bad := problems(d):
        sys.exit('transparency.json: ' + '; '.join(bad))
    db = G.DB
    if any('count' in p for p in parts(d)):
        count_years(d, gov, sqlite3.connect(f'file:{db}?mode=ro', uri=True))
    to = ROOT / f'app/static/data/{gov}/v3-transparency.json'
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(json.dumps({k: v for k, v in d.items() if k not in ('about', 'views')}, separators=(',', ':')), encoding='utf-8')
    print(to.name, to.stat().st_size, 'bytes')


assert counted([[0] * 6 + [['t'], 0, 0, 0, 0, 0, None], [0] * 6 + [[], 0, 0, 0, 0, 0, 'study'], [0] * 6 + [[], 0, 0, 0, 0, 0, None]], 5) == {'bills': '3', 'placed': '1', 'routine': '1', 'unplaced': '1', 'topics': '5'}
_item = lambda id_, status, **x: {'id': id_, 'status': status, 'answer': 'a', 'sources': [['s', 'https://x.test/']], **x}
_gap = lambda *ids: {'items': list(ids), 'title': 't', 'whose': 'ours'}
_of = lambda items, *gaps, views=(): {'groups': [{'items': items}], 'gaps': list(gaps), 'views': [{'items': list(views)}]}
_view = lambda status, **x: {'id': 'v', 'status': status, 'needs': ['A'], **x}
assert problems(_of([_item('A', 'file'), _item('B', 'not-found')], _gap('B'))) == []
assert problems(_of([_item('B', 'not-found')])) == ['B: needs exactly one gap, has 0']
assert problems(_of([_item('A', 'file')], _gap('A'))) == ['A: a gap names it, but it is not missing']
assert len(problems(_of([_item('A', 'lost'), _item('B', 'partial')], _gap('A', 'B')))) == 2
assert problems(_of([_item('A', 'file', pages=['money'], here=['2023', '2026'], provided=[['bulk']])])) == []
assert problems(_of([_item('A', 'file', pages=['money'], here=['2023', '2026'], provided=[['bulk']]), _item('B', 'file', **{'in': 'A'})])) == [] and len(problems(_of([_item('B', 'file', **{'in': 'A'})]))) == 1
assert len(problems(_of([_item('A', 'file', pages=['x'], here=['2026', '2023'], provided=[['bulk']])]))) == 2
assert len(problems(_of([_item('A', 'file', access=['paywall', 'x'])]))) == 1 and problems(_of([_item('A', 'file', access=['closed', 'x'])])) == []
assert [len(problems(_of([_item('A', 'file', pages=['money'], **x)]))) for x in ({}, {'provided': [['bulk', ['2023', '2026']], ['pages']]}, {'provided': [['slow']]}, {'provided': [['bulk', ['2026', '2023']]]})] == [1, 0, 1, 1]
assert len(problems(_of([_item('A', 'file', short=[{'text': '# votes'}, {'text': 'x', 'years': ['2026', '2023']}, {'text': '# y', 'count': 'unplaced'}])]))) == 2
assert len(problems(_of([_item('A', 'file', sources=[['x', 'https://a.gov/B.CSV'], ['y', 'https://a.gov/files']])]))) == 1
for _v, _bad in ((_view('complete', published=['2023', '2026'], loaded=['2023', '2026']), 0), (_view('some', missing='m'), 0), (_view('some'), 1), (_view('blocked', missing='m'), 1),
                 (_view('complete', published=['2023', '2026'], loaded=['2026', '2026']), 1), (_view('not-built', missing='m', needs=['Z']), 1)):
    assert len(problems(_of([_item('A', 'file')], views=[_v]))) == _bad, _v

if __name__ == '__main__':
    write(G.ID)
