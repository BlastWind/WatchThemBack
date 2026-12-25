"""Page data for the site (static/index.html); first written for the people-first page, since replaced. Adds no new judgment: every figure is a count over
what build/export_json.py, build/build_money.py and build/build_lab.py already wrote.
Writes, under static/data/<government>/: v2.json (members, directions), v3-funders.json, v2-bills.json (search index of bills)
and v2/member/<id>.json (where each member voted against most of their own party, and their topics).
Run: python3 -I build/build_v2.py [government]   (after build_lab.py's inputs exist)"""
import glob, json, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script's folder off the path
import build_lab  # noqa: E402
import government as G  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'raters'))
import ledger  # noqa: E402

D = build_lab.D
load = build_lab.load


def party_side(split):
    """'Y' or 'N': how most of a party's voting members voted; None on a tie or with no votes."""
    y, n = split
    return 'Y' if y > n else 'N' if n > y else None


def member_record(page):
    """Final passage votes of one member, each bill once in each chamber they sat in: rows of [percent of the party on its larger side, rounded down;
    votes compared; votes that broke with it], so the page can count at whatever percent the reader asks for; and every break."""
    party, seen, counts, breaks, topics = page['member']['party'], set(), {}, [], []
    for t in page['topics']:
        a = sum(1 for b in t['bills'] if b.get('toward') == 'A')
        b_ = sum(1 for b in t['bills'] if b.get('toward') == 'B')
        if a + b_:
            topics.append([t['id'], a, b_])
        for b in [x for b in t['bills'] for x in (b, *([{**b, **b['earlier']}] if 'earlier' in b else []))]:
            tally = b.get('tally')
            if b.get('vote') not in ('Y', 'N') or not tally or (b['number'], tally['body']) in seen or party not in tally['by_party']:
                continue
            seen.add((b['number'], tally['body']))
            split = tally['by_party'][party]
            side = party_side(split)
            if not side or sum(split) < 2:  # nobody else of the party voted: a member cannot break with themselves
                continue
            percent = 100 * max(split) // sum(split)
            count = counts.setdefault(percent, [0, 0])
            count[0] += 1
            count[1] += side != b['vote']
            if side != b['vote']:
                breaks.append({'number': b['number'], 'body': tally['body'], 'lis_url': b['lis_url'], 'roll_url': tally['lis_url'], 'date': tally['date'], 'vote': b['vote'],
                               'by_party': tally['by_party'], 'yeas': tally['yeas'], 'nays': tally['nays'], 'topic': t['id'], 'reason': b['reason']})
    return [[percent, *counts[percent]] for percent in sorted(counts)], breaks, topics


def build():
    lab = build_lab.build()
    out = os.path.join(D, 'v2', 'member')
    os.makedirs(out, exist_ok=True)
    # The chambers' own lists name who serves now; a member whose seat comes from anything else has left.
    left = {i for i, in sqlite3.connect(G.DB).execute("SELECT id FROM member WHERE seat_source NOT LIKE 'official%'")}
    for m in lab['members']:
        if m['id'] in left:
            m['left'] = True
        m['unity'], breaks, topics = member_record(load('member', m['id'] + '.json'))
        assert sum(broke for _, _, broke in m['unity']) == len(breaks)
        json.dump({'breaks': breaks, 'topics': topics}, open(os.path.join(out, m['id'] + '.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    index = {m['id']: i for i, m in enumerate(lab['members'])}
    funders = []
    for path in glob.glob(os.path.join(D, 'funder', '*.json')):
        f = json.load(open(path, encoding='utf-8'))
        to = [(index[g['member_id']], g['total']) for g in f['gave_to'] if g['member_id'] in index]
        if to:
            funders.append([f['id'], f['name'], f['kind'], round(sum(v for _, v in to)), len(to),
                            round(sum(v for i, v in to if lab['members'][i]['party'] == 'D'))])
    funders.sort(key=lambda f: -f[3])
    bills = {}
    for path in glob.glob(os.path.join(D, 'topic', '*.json')):
        t = json.load(open(path, encoding='utf-8'))
        for b in t['bills']:
            if not b.get('via'):  # listed under the topic it was placed on, not every broader one
                bills.setdefault(b['number'], [b['number'], b['title'], t['topic']['id']])
    return {'directions': lab['directions'], 'members': lab['members'], 'funders': funders, 'joined': ledger.people(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'period': lab['period']}, sorted(bills.values())


if __name__ == '__main__':
    lone = {'member': {'party': 'R'}, 'topics': [{'id': 't', 'bills': [{'number': 'X1', 'vote': 'Y', 'reason': '', 'lis_url': '', 'tally': {'body': 'B', 'date': '', 'lis_url': '', 'yeas': 9, 'nays': 1, 'by_party': {'R': [1, 0], 'D': [8, 1]}}}]}]}
    assert member_record(lone)[0] == [] and member_record({**lone, 'member': {'party': 'D'}})[0] == [[88, 1, 0]]
    assert party_side([61, 0]) == 'Y' and party_side([4, 18]) == 'N' and party_side([3, 3]) is None
    site, bills = build()
    assert all(50 <= percent <= 100 and 0 <= broke <= of for m in site['members'] for percent, of, broke in m['unity'])
    for name, data in (('v2.json', {k: x for k, x in site.items() if k != 'funders'}), ('v3-funders.json', site['funders']), ('v2-bills.json', bills)):
        json.dump(data, open(os.path.join(D, name), 'w', encoding='utf-8'), separators=(',', ':'))
        print(name, os.path.getsize(os.path.join(D, name)), 'bytes')
    ms = sorted(site['members'], key=lambda m: -sum(r[2] for r in m['unity']) / max(1, sum(r[1] for r in m['unity'])))
    print(len(site['funders']), 'funders,', len(bills), 'bills; most breaks:', [(m['name'], m['party'], sum(r[2] for r in m['unity']), sum(r[1] for r in m['unity'])) for m in ms[:4]])
