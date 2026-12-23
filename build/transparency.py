"""The Transparency tab: check a government's answers to the questionnaire (governments/<id>/transparency.json) and write them
as page data. A record that is missing or partial must have exactly one gap that explains it, or nothing is written.
Run: python3 -I build/transparency.py us-va      (build_v3.py does this too)"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE = {'file', 'pages'}
STATUS = HAVE | {'partial', 'not-found', 'unreachable', 'not-recorded', 'not-kept'}
WHOSE = {'government', 'ours', 'outlets'}


def problems(d):
    """Every reason not to publish these answers."""
    items = [i for g in d['groups'] for i in g['items']]
    ids, told = [i['id'] for i in items], [i for g in d['gaps'] for i in g['items']]
    short = {i['id'] for i in items if i['status'] not in HAVE}
    return [
        *(f'{i}: listed twice' for i in {x for x in ids if ids.count(x) > 1}),
        *(f"{i['id']}: unknown status {i['status']}" for i in items if i['status'] not in STATUS),
        *(f"{i['id']}: partial, but no note says how" for i in items if i['status'] == 'partial' and not i.get('note')),
        *(f"{i['id']}: no answer or no source" for i in items if not i['answer'] or not i['sources']),
        *(f"{i['id']}: bad address {u}" for i in items for _, u in i['sources'] if not re.match(r'https?://[^\s]+$', u)),
        *(f'{i}: needs exactly one gap, has {told.count(i)}' for i in sorted(short) if told.count(i) != 1),
        *(f'{i}: a gap names it, but it is not missing' for i in told if i not in short),
        *(f"{g['title']}: whose gap?" for g in d['gaps'] if g['whose'] not in WHOSE),
    ]


def write(gov):
    d = json.loads((ROOT / f'governments/{gov}/transparency.json').read_text(encoding='utf-8'))
    if bad := problems(d):
        sys.exit('transparency.json: ' + '; '.join(bad))
    to = ROOT / f'app/static/data/{gov}/v3-transparency.json'
    to.write_text(json.dumps({k: v for k, v in d.items() if k != 'about'}, separators=(',', ':')), encoding='utf-8')
    print(to.name, to.stat().st_size, 'bytes')


_item = lambda id_, status, **x: {'id': id_, 'status': status, 'answer': 'a', 'sources': [['s', 'https://x.test/']], **x}
_gap = lambda *ids: {'items': list(ids), 'title': 't', 'whose': 'ours'}
_of = lambda items, *gaps: {'groups': [{'items': items}], 'gaps': list(gaps)}
assert problems(_of([_item('A', 'file'), _item('B', 'not-found')], _gap('B'))) == []
assert problems(_of([_item('B', 'not-found')])) == ['B: needs exactly one gap, has 0']
assert problems(_of([_item('A', 'file')], _gap('A'))) == ['A: a gap names it, but it is not missing']
assert len(problems(_of([_item('A', 'lost'), _item('B', 'partial')], _gap('A', 'B')))) == 2

if __name__ == '__main__':
    write(sys.argv[1])
