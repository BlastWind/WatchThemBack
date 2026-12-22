"""Page data for the site (static/index.html). Adds no new judgment: it only reshapes the public record
that governments/us-va/normalize/build_db.py already loaded (app/trackva.db) and three LIS files (Bills.csv, History.csv, Summaries.csv).
Writes, under static/data/us-va/:
  v3-bills.json         one row per bill: number, title, outcome, chief patron, topics, final tallies
  v3/bill/<HB1>.json    one bill: summary, chief patron, every history line, every roll call with each member's vote
  v3-days.json          per member, per day: votes cast and votes missed (every stage)
  v3-politicians.json   every candidate for the five offices, by seat and election (build_politicians.py)
  v3-committees.json    every committee and subcommittee with its members ({id: [name, body, parent id, [member ids]]})
  v3-gifts.json         every donor-to-member total, for the money web (summed from static/data/us-va/funder/*.json)
Not here: co-patrons (Sponsors.csv has not been downloaded) and bill text.
Run: python3 -I build/build_v3.py   (after build_db.py; the site also reads what build_v2.py writes)"""
import csv, glob, html, json, os, re, sqlite3, sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'governments', 'us-va', 'normalize'))  # build_db, Virginia's: step 2 of plan.md's order of work ends this
import build_db  # noqa: E402
import build_money  # noqa: E402

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app', 'static', 'data', 'us-va')  # shortcut: Virginia is the only government built; the reorg's shared build takes the id as an argument.


def iso(d):
    """'2/18/2026' -> '2026-02-18'; blank or odd -> ''."""
    y, m, day = build_db.mdy(d)
    return '%04d-%02d-%02d' % (y, m, day) if y else ''


def key(number):
    """'HB 19', 'HB0019' or 'HB19' -> 'HB19': the bill's name in file names and addresses."""
    m = re.fullmatch(r'([A-Z]+)\s*0*(\d+)', number.strip())
    return m.group(1) + m.group(2) if m else ''


def plain(markup):
    """An LIS summary as plain text: tags dropped, entities decoded, runs of space collapsed."""
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', markup)).split())


def read(name):
    with open(build_db.LIS / name, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def build():
    con = sqlite3.connect(build_db.DB)
    party = dict(con.execute('SELECT id, party FROM member'))
    by_lis = dict(con.execute('SELECT lis_id, id FROM member'))
    bills = {key(n): {'id': i, 'number': n, 'title': t, 'lis_url': u} for i, n, t, u in con.execute('SELECT id, number, title_raw, lis_url FROM bill')}
    by_id = {b['id']: k for k, b in bills.items()}
    for b in bills.values():
        b.update(topics=[], history=[], rolls={}, outcome=None, patron=None, introduced='', summary='', summary_kind='', referred=[], governor=[], laws=None)
    for bid, cid in con.execute('SELECT bill_id, committee_id FROM bill_committee ORDER BY rowid'):  # in history order, each committee once
        if cid not in bills[by_id[bid]]['referred']:
            bills[by_id[bid]]['referred'].append(cid)
    if con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'governor_action'").fetchone()[0]:  # build_politicians.py
        for bid, date, action, chapter, name in con.execute("""SELECT g.bill_id, g.date, g.action, g.chapter, p.name FROM governor_action g
                                                               JOIN politician p ON p.id = g.politician_id ORDER BY g.date, g.rowid"""):
            bills[by_id[bid]]['governor'].append([date, action, chapter, name])
    if con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'bill_law'").fetchone()[0]:  # build_law.py; None = not looked for
        for b in bills.values():
            b['laws'] = []
        for bid, sec, heading, url in con.execute('SELECT bl.bill_id, l.section, l.heading, l.url FROM bill_law bl JOIN law l ON l.id = bl.law_id ORDER BY l.section'):
            bills[by_id[bid]]['laws'].append([sec, heading, url])
    for bid, outcome, chamber, place, date, raw in con.execute('SELECT bill_id, outcome, chamber, place, date_raw, outcome_raw FROM outcome'):
        bills[by_id[bid]]['outcome'] = {'outcome': outcome, 'chamber': build_db.BODY.get(chamber, ''), 'place': place, 'date': iso(date), 'line': raw}
    for bid, topic, end, reason, basis in con.execute('SELECT bill_id, topic_id, end, reason, basis FROM assignment'):
        bills[by_id[bid]]['topics'].append({'id': topic, 'end': end, 'reason': reason, 'basis': basis})

    votes = defaultdict(lambda: {'Y': [], 'N': [], 'O': []})
    days = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    roll_day = {}
    for rid, bid, body, stage, date, yeas, nays, url, committee in con.execute(
            'SELECT id, bill_id, body, stage, date_raw, yeas, nays, lis_url, committee FROM roll_call'):
        roll_day[rid] = iso(date)
        bills[by_id[bid]]['rolls'][rid.rsplit('-', 1)[-1]] = {'rid': rid, 'body': body, 'stage': stage, 'date': iso(date), 'yeas': yeas, 'nays': nays, 'url': url, 'committee': committee or ''}
    for rid, member, vote in con.execute('SELECT roll_call_id, member_id, vote FROM member_vote'):
        votes[rid][vote if vote in 'YN' else 'O'].append(member)
        days[member][roll_day[rid]][0 if vote in ('Y', 'N', 'A') else 1] += 1  # X is "not voting"
    for b in bills.values():
        for r in b['rolls'].values():
            v = votes[r.pop('rid')]
            r['votes'] = {k: sorted(ids) for k, ids in v.items()}
            r['by_party'] = {p: [sum(party[m] == p for m in v['Y']), sum(party[m] == p for m in v['N'])] for p in sorted({party[m] for m in v['Y'] + v['N']})}

    for row in read('Bills.csv'):
        b = bills.get(key(row['Bill_id']))
        if b:
            b['patron'] = {'id': by_lis.get(row['Patron_id']), 'name': row['Patron_name'].strip()}
            b['introduced'] = iso(row['Introduction_date'])
    for row in read('History.csv'):
        b = bills.get(key(row['Bill_id']))
        if b:
            chamber, _, text = row['History_description'].strip().partition(' ')
            ref = row['History_refid'].strip()
            b['history'].append([iso(row['History_date']), chamber, text, ref if ref in b['rolls'] else ''])
    for row in read('Summaries.csv'):  # later rows are later versions: the last one wins
        b = bills.get(key(row['SUM_BILNO']))
        if b:
            b['summary'], b['summary_kind'] = plain(row['SUMMARY_TEXT']), row['SUMMARY_TYPE'].strip().capitalize()

    def final(b, body):
        calls = [r for r in b['rolls'].values() if r['stage'] == 'final passage' and r['body'] == body]
        return [[r['yeas'], r['nays']] for r in sorted(calls, key=lambda r: r['date'])[-1:]]

    index = [[k, b['number'], b['title'], b['outcome'] and b['outcome']['outcome'], b['patron'] and b['patron']['id'], b['patron'] and b['patron']['name'],
              sorted({t['id'] for t in b['topics']}), (final(b, 'House') or [None])[0], (final(b, 'Senate') or [None])[0], b['introduced']]
             for k, b in sorted(bills.items(), key=lambda kb: (re.sub(r'\d', '', kb[0]), int(re.sub(r'\D', '', kb[0]))))]
    return bills, index, {m: sorted([d, c, x] for d, (c, x) in ds.items() if d) for m, ds in days.items()}


def committees():
    """{committee id: [name, body, parent id or '', [member ids]]} for every committee and subcommittee."""
    con = sqlite3.connect(build_db.DB)
    out = {i: [n, b, p or '', []] for i, n, b, p in con.execute('SELECT id, name, body, parent_id FROM committee ORDER BY id')}
    for c, m in con.execute('SELECT committee_id, member_id FROM committee_seat ORDER BY committee_id, member_id'):
        out[c][3].append(m)
    return out


def politicians():
    """[[office name, body, district, [[cycle, kind, [[politician id, name, party, member id, result, votes, source, raised]]]]]] for each seat that
    had a candidate, statewide first, then Senate and House by district; [] before build_politicians.py has run."""
    con = sqlite3.connect(build_db.DB)
    if not con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'candidacy'").fetchone()[0]:
        return []
    raised = dict(con.execute("SELECT politician_id, ROUND(SUM(amount)) FROM contribution GROUP BY politician_id"))  # every committee of theirs, the whole period
    seats = {}
    for oid, oname, body, district, cyc, kind, pid, name, party, mid, result, votes, src in con.execute("""
            SELECT o.id, o.name, o.body, o.district, e.cycle, e.kind, p.id, p.name, c.party, p.member_id, c.result, c.votes, c.result_source
            FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id JOIN politician p ON p.id = c.politician_id
            ORDER BY c.result = 'election not held yet', e.cycle DESC, c.result LIKE 'won%' DESC, c.votes IS NULL, c.votes DESC, p.name"""):
        seat = seats.setdefault(oid, [oname, body, district, {}])
        seat[3].setdefault((cyc, kind), []).append([pid, name, party, mid, result, votes, src or "", raised.get(pid)])
    rank = {'Governor': 0, 'Lieutenant Governor': 1, 'Attorney General': 2, 'Senator': 3, 'Delegate': 4}
    order = lambda s: (rank[s[0]], int(s[2] or 0))
    return [[s[0], s[1], s[2], [[c, k, ps] for (c, k), ps in s[3].items()]] for s in sorted(seats.values(), key=order)]


def statewide(raised):
    """[id, name, party, dollars raised, [[office, cycle, result, votes, source], ...] latest held first, {governor's act: bills}] for everyone who
    raised money and ran for Governor, Lieutenant Governor or Attorney General; winners first. The name is the ballot's where there was one."""
    con = sqlite3.connect(build_db.DB)
    if not con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'candidacy'").fetchone()[0]:
        return []
    acts, out = {}, {}
    for pid, act, n in con.execute('SELECT politician_id, action, COUNT(DISTINCT bill_id) FROM governor_action GROUP BY 1, 2'):
        acts.setdefault(pid, {})[act] = n
    for pid, name, party, office, cyc, result, votes, src, ballot in con.execute("""
            SELECT p.id, p.name, c.party, o.name, e.cycle, c.result, c.votes, c.result_source,
                   (SELECT r.candidate FROM result r WHERE r.office_id = o.id AND r.source = c.result_source AND r.votes = c.votes)
            FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id JOIN politician p ON p.id = c.politician_id
            WHERE o.body = 'statewide' ORDER BY c.result = 'election not held yet', c.result = 'won' DESC, e.cycle DESC, c.votes IS NULL, o.name"""):
        p = out.setdefault(pid, [pid, ballot or name, party, raised.get(pid) or 0, [], acts.get(pid, {})])
        p[4].append([office, cyc, result, votes, src or ''])
    return sorted((p for p in out.values() if p[3] > 0), key=lambda p: (p[4][0][2] != 'won', -p[3]))


NAMED_FROM = 25000  # dollars: a person outside every top 25 is named only from here up; the rest are one unnamed total


def outside(names, members, place):
    """Donors outside every politician's 25 largest, so that each is counted in its own kind. more: [[funder id, name, kind, [[index into members, dollars], ...],
    [[index into statewide, dollars], ...]], ...] for every group, and for people who gave NAMED_FROM or more; small: everyone else, added together.
    names: {funder id: the name its own file shows}, to check that the names here are chosen the same way."""
    con = sqlite3.connect(build_db.DB)
    kind, to, spelled, parts = dict(con.execute('SELECT id, kind FROM funder')), defaultdict(lambda: defaultdict(float)), defaultdict(dict), defaultdict(list)
    for f, m, p, x in con.execute('SELECT funder_id, member_id, politician_id, SUM(amount) FROM contribution GROUP BY 1, 2, 3'):
        who = ('m', members[m]) if m in members else ('s', place[p]) if p in place else None
        if who:
            to[f][who] += x
    for f, raw, n in con.execute('SELECT funder_id, raw_donor_name, COUNT(*) FROM contribution GROUP BY 1, 2'):
        spelled[f][raw] = n
    for old, new in con.execute('SELECT from_id, into_id FROM funder_merge'):
        parts[new].append(old)
    shown = {r['funder_id']: r['shown_name'] for r in csv.DictReader(open(build_money.OUT / 'shown_names.csv', encoding='utf-8', newline=''))}
    name = lambda f: build_money.shown_name(spelled[f], [f, *parts[f]], shown)
    assert all(name(f) == n for f, n in names.items()), [(n, name(f)) for f, n in names.items() if name(f) != n][:5]
    split = lambda t: [sorted(([i, round(x)] for (w, i), x in t.items() if w == side and round(x) > 0), key=lambda e: -e[1]) for side in 'ms']
    more, small, people = [], defaultdict(float), 0
    for f, t in to.items():
        if f in names:
            continue
        if kind[f] != 'individual' or (sum(t.values()) >= NAMED_FROM and f != build_money.SMALL):
            if any(split(t)):
                more.append([f, name(f), kind[f], *split(t)])
        else:
            people += f != build_money.SMALL
            for w, x in t.items():
                small[w] += x
    return sorted(more), {'people': people, 'under': NAMED_FROM, 'gifts': split(small)[0], 'gave': split(small)[1]}


def gifts():
    """{members: [member id], gifts: {funder id: [[index into members, dollars], ...] largest first}, industries: {id: name},
    industry: {funder id: industry id}} for members of this session; statewide: statewide() and gave: the same as gifts for them;
    extra: [[funder id, name, kind]] for donors who gave to them and to no member. A funder has a file only if it is among some politician's 25 largest;
    more and small are the rest: outside()."""
    members = [m['id'] for m in json.load(open(os.path.join(D, 'members.json'), encoding='utf-8'))]
    index, out, names, kind, filed = {m: i for i, m in enumerate(members)}, {}, {}, {}, {}
    raised = dict(sqlite3.connect(build_db.DB).execute('SELECT politician_id, ROUND(SUM(amount)) FROM contribution GROUP BY politician_id'))
    wide = statewide(raised)
    place, gave, extra = {p[0]: i for i, p in enumerate(wide)}, {}, []
    for path in glob.glob(os.path.join(D, 'funder', '*.json')):
        f = json.load(open(path, encoding='utf-8'))
        filed[f['id']] = f['name']
        to = sorted(([index[g['member_id']], round(g['total'])] for g in f['gave_to'] if g['member_id'] in index), key=lambda e: -e[1])
        state = sorted(([place[g['politician_id']], round(g['total'])] for g in f['gave_to'] if g['politician_id'] in place), key=lambda e: -e[1])
        if to:
            out[f['id']] = to
        if state:
            gave[f['id']] = state
            if not to:
                extra.append([f['id'], f['name'], f['kind']])
        if (to or state) and f['industry']:
            kind[f['id']] = f['industry']['id']
            names[f['industry']['id']] = f['industry']['name']
    seated = {p[0]: place[p[0]] for p in wide if any(r[2] == 'won' for r in p[4])}  # the page shows no one who lost, so nor their donors
    more, small = outside(filed, index, seated)
    label = {f: (i, n) for f, i, n in sqlite3.connect(build_db.DB).execute('SELECT funder_id, industry_id, name FROM funder_industry JOIN industry ON industry.id = industry_id')}
    for f in more:
        if f[0] in label:
            kind[f[0]], names[label[f[0]][0]] = label[f[0]]
    # Every dollar raised by the people shown is in exactly one place.
    placed = sum(x for es in (*out.values(), *(f[3] for f in more), small['gifts']) for _, x in es) + sum(x for es in (*gave.values(), *(f[4] for f in more), small['gave']) for i, x in es if i in seated.values())
    due = sum(raised.get(p) or 0 for p in {*members, *seated})
    assert abs(placed - due) < 5000, (placed, due)  # gifts are rounded to the dollar, one donor and politician at a time
    return {'more': more, 'small': small, 'members': members, 'gifts': out, 'industries': names, 'industry': kind, 'statewide': wide, 'gave': gave, 'extra': sorted(extra)}


if __name__ == '__main__':
    assert iso('2/3/2026') == '2026-02-03' and iso('') == '' and key('HB0019') == key('HB 19') == 'HB19'
    assert plain("<p class=sumtext><b>Minimum&nbsp;wage.</b>  Raises it.</p>") == 'Minimum wage. Raises it.'
    bills, index, days = build()
    for b in bills.values():
        for r in b['rolls'].values():  # the counted votes are the roll call's own totals
            assert (len(r['votes']['Y']), len(r['votes']['N'])) == (r['yeas'], r['nays']), (b['number'], r)
            assert [sum(c) for c in zip(*r['by_party'].values())] in ([r['yeas'], r['nays']], []), (b['number'], r)
    os.makedirs(os.path.join(D, 'v3', 'bill'), exist_ok=True)
    for k, b in bills.items():
        json.dump({f: v for f, v in b.items() if f != 'id'}, open(os.path.join(D, 'v3', 'bill', k + '.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    web, coms, pols = gifts(), committees(), politicians()
    assert all(c in coms for b in bills.values() for c in b['referred'])
    assert all(t > 0 for to in web['gifts'].values() for _, t in to[:1])
    for name, data in (('v3-bills.json', index), ('v3-days.json', days), ('v3-gifts.json', web), ('v3-committees.json', coms), ('v3-politicians.json', pols)):
        json.dump(data, open(os.path.join(D, name), 'w', encoding='utf-8'), separators=(',', ':'))
        print(name, os.path.getsize(os.path.join(D, name)), 'bytes')
    print(len(bills), 'bills;', sum(1 for b in bills.values() if b['patron'] and b['patron']['id']), 'with a chief patron matched;',
          sum(1 for b in bills.values() if b['summary']), 'with a summary;', sum(len(b['rolls']) for b in bills.values()), 'roll calls;',
          len(web['gifts']), 'donors,', sum(len(to) for to in web['gifts'].values()), 'donor-member pairs')
