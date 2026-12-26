"""Page data for the site (static/index.html), for any government: python3 -I build/build_v3.py [government]
Adds no new judgment and reads no raw file: it only reshapes the standard tables (build/tables.py) that the earlier steps filled.
Writes, under static/data/<government>/:
  v3-bills.json         one row per bill: key, name, title, outcome, chief patron, topics, final tallies, first day, session, the committee it was first sent to, the kind of routine business it is or null, a letter for the end it moves toward on each topic (A, B, m for both), and its own subjects if it is on no topic
  v3/bill/<HB1>.json    one bill: summary, patrons, every history line, every roll call with each member's vote ('2025-HB1' for an earlier session's)
  v3-days.json          per member, per day: votes cast and votes missed (every stage)
  v3-offices.json       what the holders of the statewide offices did in them (the government's offices.json and terms.csv)
  v3-transparency.json  what the public record holds and lacks (the government's transparency.json, checked by build/transparency.py)
  v3-politicians.json   every candidate for the offices agreed, by seat and election
  v3-committees.json    every committee and subcommittee with its members ({id: [name, body, parent id, [member ids now], {earlier session: [member ids]}]})
  v3-gifts.json         every donor-to-member total, for the money web (summed from funder/*.json)
  v3-flows.json         what the money web adds to it: people who ran and lost, and each donor's payments to groups, other campaigns and ballot measures
Not here: bill text.
Runs last (build/build_all.py); the site also reads what build_v2.py writes."""
import csv, glob, json, os, re, shutil, sqlite3, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'raters')]  # -I leaves the script's folder off the path
import government as G  # noqa: E402
import names as N  # noqa: E402
import pack  # noqa: E402
from export_json import bill_sort  # noqa: E402
from government import iso  # noqa: E402
import tables  # noqa: E402
import transparency  # noqa: E402
import views  # noqa: E402

D = str(G.PAGE)


def roll_ref(rid):
    """(session, what the source calls it) of a roll call's id, <prefix>-<session>-<a word>-<ref>. Any other shape could give two votes one name, and lose one."""
    m = re.fullmatch(re.escape(G.PREFIX) + r'-([^-]+)-[a-z]+-(.+)', rid)
    assert m, f"roll call id {rid!r}: write it {G.PREFIX}-<session>-vote-<ref>, the ref unique in that session (goal/README.md)"
    return m.groups()


def roll_key(newest, session, ref):
    """A roll call's name on its bill's page: its LIS id, with the session in front when an earlier session's file holds it (ids repeat from year to year)."""
    return ref if session == newest else f'{session}-{ref}'


def build():
    con = sqlite3.connect(G.DB)
    party = dict(con.execute('SELECT id, party FROM member'))
    bills = {k: {'id': i, 'number': label, 'title': t, 'lis_url': u, 'session': s, 'patrons': []} for i, k, label, t, u, s in con.execute('SELECT id, key, label, title_raw, lis_url, session FROM bill')}
    by_id = {b['id']: k for k, b in bills.items()}
    for b in bills.values():
        b.update(topics=[], history=[], rolls={}, outcome=None, patron=None, introduced='', summary='', summary_kind='', referred=[], governor=[], laws=None, routine=None, subjects=[])
    for bid, cid in con.execute('SELECT bill_id, committee_id FROM bill_committee ORDER BY rowid'):  # in history order, each committee once
        if cid not in bills[by_id[bid]]['referred']:
            bills[by_id[bid]]['referred'].append(cid)
    if tables.holds(con, 'governor_action'):  # the government's election loader
        for bid, date, action, chapter, name in con.execute("""SELECT g.bill_id, g.date, g.action, g.chapter, p.name FROM governor_action g
                                                               JOIN politician p ON p.id = g.politician_id ORDER BY g.date, g.rowid"""):
            bills[by_id[bid]]['governor'].append([date, action, chapter, name])
    if tables.holds(con, 'bill_law'):  # the law loader; None = not looked for
        for b in bills.values():
            b['laws'] = []
        for bid, sec, heading, url in con.execute('SELECT bl.bill_id, l.section, l.heading, l.url FROM bill_law bl JOIN law l ON l.id = bl.law_id ORDER BY l.section'):
            bills[by_id[bid]]['laws'].append([sec, heading, url])
    for bid, outcome, chamber, place, date, raw in con.execute('SELECT bill_id, outcome, chamber, place, date_raw, outcome_raw FROM outcome'):
        bills[by_id[bid]]['outcome'] = {'outcome': outcome, 'chamber': G.LETTER.get(chamber, ''), 'place': place, 'date': iso(date), 'line': raw}
    for bid, topic, end, reason, basis, central in con.execute('SELECT bill_id, topic_id, end, reason, basis, centrality FROM assignment ORDER BY centrality, topic_id'):  # main before secondary
        bills[by_id[bid]]['topics'].append({'id': topic, 'end': end, 'reason': reason, 'basis': basis, 'centrality': central})
    for bid, kind in con.execute('SELECT bill_id, kind FROM bill_routine'):
        bills[by_id[bid]]['routine'] = kind
    for bid, subject in con.execute('SELECT bill_id, subject_id FROM bill_subject ORDER BY subject_id'):
        bills[by_id[bid]]['subjects'].append(subject)

    votes = defaultdict(lambda: {'Y': [], 'N': [], 'O': []})
    days = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    roll_day, newest = {}, dict(con.execute('SELECT id, last_session FROM bill'))
    for rid, bid, body, stage, date, yeas, nays, url, committee, said_y, said_n in con.execute(
            'SELECT id, bill_id, body, stage, date_raw, yeas, nays, lis_url, committee, printed_yeas, printed_nays FROM roll_call'):
        roll_day[rid] = iso(date)
        k = roll_key(newest[bid], *roll_ref(rid))
        assert k not in bills[by_id[bid]]['rolls'], f'two roll calls of {bid} would both be called {k}'
        bills[by_id[bid]]['rolls'][k] = {'rid': rid, 'body': body, 'stage': stage, 'date': iso(date), 'yeas': yeas, 'nays': nays, 'url': url, 'committee': committee or '', **({'printed': [said_y, said_n]} if said_y is not None and (said_y, said_n) != (yeas, nays) else {})}
    for rid, member, vote in con.execute('SELECT roll_call_id, member_id, vote FROM member_vote'):
        votes[rid][vote if vote in 'YN' else 'O'].append(member)
        days[member][roll_day[rid]][0 if vote in ('Y', 'N', 'A') else 1] += 1  # X is "not voting"
    for b in bills.values():
        for r in b['rolls'].values():
            v = votes[r.pop('rid')]
            r['votes'] = {k: sorted(ids) for k, ids in v.items()}
            r['by_party'] = {p: [sum(party[m] == p for m in v['Y']), sum(party[m] == p for m in v['N'])] for p in sorted({party[m] for m in v['Y'] + v['N']})}

    for bid, chief, name, introduced, summary, kind in con.execute('SELECT id, chief_id, chief_name, introduced, summary, summary_kind FROM bill'):
        bills[by_id[bid]].update(patron={'id': chief, 'name': name}, introduced=iso(introduced), summary=summary, summary_kind=kind)
    for bid, date, letter, line, call in con.execute('SELECT bill_id, date_raw, letter, line, roll_call_id FROM bill_history ORDER BY rowid'):
        b, k = bills[by_id[bid]], ''
        if call:
            k = roll_key(newest[bid], *roll_ref(call))
        b['history'].append([iso(date), letter, line, k if k in b['rolls'] else ''])
    for bid, member, role in con.execute("SELECT bill_id, member_id, role FROM bill_patron WHERE role != 'chief patron' ORDER BY rowid"):
        bills[by_id[bid]]['patrons'].append([member, role])

    def final(b, body):
        calls = [r for r in b['rolls'].values() if r['stage'] == 'final passage' and r['body'] == body]
        return [[r['yeas'], r['nays']] for r in sorted(calls, key=lambda r: r['date'])[-1:]]

    index = [[k, b['number'], b['title'], b['outcome'] and b['outcome']['outcome'], b['patron'] and b['patron']['id'], b['patron'] and b['patron']['name'],
              sorted({t['id'] for t in b['topics']}), *[(final(b, body) or [None])[0] for body in (*G.BODIES, None)[:2]], b['introduced'], b['session'], (b['referred'] or [''])[0], b['routine'],
              ''.join(end[0] for _, end in sorted({t['id']: t['end'] for t in b['topics']}.items())), b['subjects']]
             for k, b in sorted(bills.items(), key=lambda kb: bill_sort(kb[1]))]
    return bills, index, {m: sorted([d, c, x] for d, (c, x) in ds.items() if d) for m, ds in days.items()}


def committees():
    """{committee id: [name, body, parent id or '', [members now], {earlier session: [members then]}]} for every committee and subcommittee."""
    con = sqlite3.connect(G.DB)
    out = {i: [n, b, p or '', [], {}] for i, n, b, p in con.execute('SELECT id, name, body, parent_id FROM committee ORDER BY id')}
    now = con.execute('SELECT MAX(session) FROM committee_seat').fetchone()[0]
    for c, m, s in con.execute('SELECT committee_id, member_id, session FROM committee_seat ORDER BY session DESC, committee_id, member_id'):
        (out[c][3] if s == now else out[c][4].setdefault(s, [])).append(m)
    return out


def seated_together(con):
    """{politician id: office} for whoever sits now in an office that several hold at once by elections of different years, such as a court's judges: the card says
    "several", and the terms list only those who sit there. For such an office the latest election does not say who is in."""
    several = {n for n, card in json.loads((G.HOME / 'offices.json').read_text(encoding='utf-8'))['offices'].items() if card.get('several')}
    return {p: o for o, p in con.execute('SELECT office, politician_id FROM office_term') if o in several}, several


def politicians():
    """[[office name, body, district, [[cycle, kind, [[politician id, name, party, member id, result, votes, source, raised,
    [from people, from businesses and groups, from political committees] or None]]]]]] for each seat that
    had a candidate, in the order names.json lists the offices, then by district; [] when no candidacy is loaded."""
    con = sqlite3.connect(G.DB)
    if not tables.holds(con, 'candidacy'):
        return []
    raised = dict(con.execute("SELECT politician_id, ROUND(SUM(amount)) FROM contribution GROUP BY politician_id"))  # every committee of theirs, the whole period
    split = defaultdict(lambda: [0, 0, 0])
    for pid, kind, x in con.execute('SELECT c.politician_id, f.kind, SUM(c.amount) FROM contribution c JOIN funder f ON f.id = c.funder_id GROUP BY 1, 2'):
        split[pid][('individual', 'business or organisation', 'political committee').index(kind)] += x
    assert all(abs(sum(split[p]) - x) < 1 for p, x in raised.items())
    split = {p: [round(x) for x in xs] for p, xs in split.items()}
    (sits, several), seats = seated_together(con), {}
    ballot = {p[0]: p[1] for p in statewide(raised)}  # one name on every page: "Jay C. Jones", not the filing's "Jerrauld Charles Corey Jones"
    for oid, oname, body, district, cyc, kind, pid, name, party, mid, result, votes, src in con.execute("""
            SELECT o.id, o.name, o.body, o.district, e.cycle, e.kind, p.id, p.name, c.party, p.member_id, c.result, c.votes, c.result_source
            FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id JOIN politician p ON p.id = c.politician_id
            ORDER BY c.result = 'election not held yet', e.cycle DESC, c.result LIKE 'won%' DESC, c.votes IS NULL, c.votes DESC, p.name"""):
        if oname in several:  # a seat of their own for each who sits there, and a seat with no body for those who do not, or not yet
            oid, body = (oid, pid), body if sits.get(pid) == oname else ''
        seat = seats.setdefault(oid, [oname, body, district, {}])
        race = seat[3].setdefault((cyc, kind), [])
        if any(p[0] == pid for p in race):  # two committees filed for one race: one candidate
            continue
        race.append([pid, name if mid else ballot.get(pid, name), party, mid, result, votes, src or "", raised.get(pid), split.get(pid)])
    order = lambda s: (G.NAMES['offices'].index(s[0]), N.in_order(s[2]))
    return [[s[0], s[1], s[2], [[c, k, ps] for (c, k), ps in s[3].items()]] for s in sorted(seats.values(), key=order)]


def offices():
    """{politician id: the role card of the statewide office they hold or held (the government's offices.json), with what the bill histories show they did
    under it}: acts [[bill, date, action]] for an office that signs bills, ties [[bill, date, vote or '', yeas, nays, roll call, the line]] for one that breaks them;
    since and until: their first and last day (terms.csv), until '' for whoever holds it now."""
    con, out = sqlite3.connect(G.DB), {}
    cards = json.loads((G.HOME / 'offices.json').read_text(encoding='utf-8'))['offices']
    held = con.execute('SELECT office, since, politician_id FROM office_term ORDER BY since, rowid').fetchall()
    loaded_from, = con.execute('SELECT MIN(starts) FROM session WHERE held').fetchone()
    tied = lambda body: [[n, iso(d), chair, y, x, url, line] for n, d, chair, line, y, x, url in con.execute(
        "SELECT b.key, r.date_raw, r.chair, r.line, r.yeas, r.nays, r.lis_url FROM roll_call r JOIN bill b ON b.id = r.bill_id WHERE r.body = ? AND r.stage IN ('floor', 'final passage') AND (r.yeas = r.nays OR r.chair != '')", (body,))]
    for name, since, pid in held:
        card, until = cards.get(name) or cards[name.split(', ')[0]], min((s for n, s, _ in held if n == name and s > since), default='')
        until = '' if card.get('several') else until
        entry = {'office': name, 'since': since, 'until': until, **{k: card[k] for k in ('does', 'source', 'source_name', 'untracked')}}
        holder = (pid,)
        if 'signs' in card['powers'] and tables.holds(con, 'governor_action') and (not until or until > loaded_from):  # an earlier governor's acts are not loaded: no count of none is shown
            entry['acts'] = [list(r) for r in con.execute('SELECT b.key, g.date, g.action FROM governor_action g JOIN bill b ON b.id = g.bill_id WHERE g.politician_id = ? ORDER BY g.date, g.rowid', holder)]
        if 'ties' in card['powers']:
            entry['presides'] = card['presides']
            entry['ties'] = sorted((t for t in tied(card['presides']) if since <= t[1] and (not until or t[1] < until)), key=lambda t: t[1])
        assert pid not in out, ('one person held two statewide offices: the page shows one', pid)
        out[pid] = entry
    return out


def statewide(raised):
    """[id, name, party, dollars raised, [[office, cycle, result, votes, source], ...] latest held first, {governor's act: bills}] for everyone who
    raised money and ran for an office the whole place elects; winners first. The name is the ballot's where there was one."""
    con = sqlite3.connect(G.DB)
    if not tables.holds(con, 'candidacy'):
        return []
    acts, out = {}, {}
    for pid, act, n in con.execute('SELECT politician_id, action, COUNT(DISTINCT bill_id) FROM governor_action GROUP BY 1, 2'):
        acts.setdefault(pid, {})[act] = n
    for pid, name, party, office, cyc, result, votes, src, ballot in con.execute("""
            SELECT p.id, p.name, c.party, o.name, e.cycle, c.result, c.votes, c.result_source,
                   (SELECT r.candidate FROM result r WHERE r.office_id = o.id AND r.source = c.result_source AND r.votes = c.votes)
            FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id JOIN politician p ON p.id = c.politician_id
            WHERE o.body = 'statewide' ORDER BY c.result = 'election not held yet', c.result LIKE 'won%' DESC, e.cycle DESC, c.votes IS NULL, o.name"""):
        p = out.setdefault(pid, [pid, ballot or name, party, raised.get(pid) or 0, [], acts.get(pid, {})])
        run = [office, cyc, result, votes, src or '']
        if run not in p[4]:
            p[4].append(run)
    return sorted((p for p in out.values() if p[3] > 0), key=lambda p: (not p[4][0][2].startswith('won'), -p[3]))


NAMED_FROM = 25000  # dollars: a person outside every top 25 is named only from here up; the rest are one unnamed total


def namer(con):
    """funder id -> the name shown for it, chosen as build_money.py chooses it."""
    spelled, parts = defaultdict(dict), defaultdict(list)
    for f, raw, n in con.execute('SELECT funder_id, raw_donor_name, COUNT(*) FROM contribution GROUP BY 1, 2'):
        spelled[f][raw] = n
    for old, new in con.execute('SELECT from_id, into_id FROM funder_merge'):
        parts[new].append(old)
    shown = {r['funder_id']: r['shown_name'] for r in G.read_held(G.data('money') / 'shown_names.csv')}
    return lambda f: N.shown_name(spelled[f], [f, *parts[f]], shown)


def outside(names, members, place):
    """Donors outside every politician's 25 largest, so that each is counted in its own kind. more: [[funder id, name, kind, [[index into members, dollars], ...],
    [[index into statewide, dollars], ...]], ...] for every group, and for people who gave NAMED_FROM or more; small: everyone else, added together.
    names: {funder id: the name its own file shows}, to check that the names here are chosen the same way."""
    con = sqlite3.connect(G.DB)
    kind, to, name = dict(con.execute('SELECT id, kind FROM funder')), defaultdict(lambda: defaultdict(float)), namer(con)
    for f, m, p, x in con.execute('SELECT funder_id, member_id, politician_id, SUM(amount) FROM contribution GROUP BY 1, 2, 3'):
        who = ('m', members[m]) if m in members else ('s', place[p]) if p in place else None
        if who:
            to[f][who] += x
    assert all(name(f) == n for f, n in names.items()), [(n, name(f)) for f, n in names.items() if name(f) != n][:5]
    split = lambda t: [sorted(([i, round(x)] for (w, i), x in t.items() if w == side and round(x) > 0), key=lambda e: -e[1]) for side in 'ms']
    more, small, people = [], defaultdict(float), 0
    for f, t in to.items():
        if f in names:
            continue
        if kind[f] != 'individual' or (sum(t.values()) >= NAMED_FROM and f != N.SMALL):
            if any(split(t)):
                more.append([f, name(f), kind[f], *split(t)])
        else:
            people += f != N.SMALL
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
    raised = dict(sqlite3.connect(G.DB).execute('SELECT politician_id, ROUND(SUM(amount)) FROM contribution GROUP BY politician_id'))
    wide = statewide(raised)
    place, gave, extra = {p[0]: i for i, p in enumerate(wide)}, {}, []
    for path in glob.glob(os.path.join(D, 'funder', '*.json')):
        f = json.load(open(path, encoding='utf-8'))
        filed[f['id']] = f['name']
        to = sorted(([index[g['member_id']], round(g['total'])] for g in f['gave_to'] if g['member_id'] in index and round(g['total']) > 0), key=lambda e: -e[1])
        state = sorted(([place[g['politician_id']], round(g['total'])] for g in f['gave_to'] if g['politician_id'] in place and g['politician_id'] not in index and round(g['total']) > 0), key=lambda e: -e[1])  # refunded in full, or more: nothing given, as in outside(). A member who also ran statewide is one person, counted as a member
        if to:
            out[f['id']] = to
        if state:
            gave[f['id']] = state
            if not to:
                extra.append([f['id'], f['name'], f['kind']])
        if (to or state) and f['industry']:
            kind[f['id']] = f['industry']['id']
            names[f['industry']['id']] = f['industry']['name']
    seated = {p[0]: place[p[0]] for p in wide if any(r[2].startswith('won') for r in p[4])}  # the page shows no one who lost, so nor their donors
    more, small = outside(filed, index, seated)
    label = {f: (i, n) for f, i, n in sqlite3.connect(G.DB).execute('SELECT funder_id, industry_id, name FROM funder_industry JOIN industry ON industry.id = industry_id')}
    for f in more:
        if f[0] in label:
            kind[f[0]], names[label[f[0]][0]] = label[f[0]]
    # Every dollar raised by the people shown is in exactly one place.
    placed = sum(x for es in (*out.values(), *(f[3] for f in more), small['gifts']) for _, x in es) + sum(x for es in (*gave.values(), *(f[4] for f in more), small['gave']) for i, x in es if i in seated.values())
    due = sum(raised.get(p) or 0 for p in {*members, *seated})
    assert abs(placed - due) < 5000, (placed, due)  # gifts are rounded to the dollar, one donor and politician at a time
    return {'more': more, 'small': small, 'members': members, 'gifts': out, 'industries': names, 'industry': kind, 'statewide': wide, 'gave': gave, 'extra': sorted(extra)}


SINCE, GROUPS = G.NAMES['results_from'], ('PAC', 'party', 'out-of-state PAC')  # the first cycle whose losers are shown; the committees that count as groups
def pictures():
    """{politician or funder id: [file, page it is from, credit, licence, licence address]}: portraits and logos beyond the
    legislature's own photos. The files are copied to pictures/."""
    src, out = str(G.data('pictures')), os.path.join(D, 'pictures')
    shutil.rmtree(out, ignore_errors=True)  # a picture taken off the list leaves the site
    os.makedirs(out)
    found = {}
    for name in ('people.csv', 'logos.csv'):
        if not os.path.exists(os.path.join(src, name)):
            continue
        for r in csv.DictReader(open(os.path.join(src, name), encoding='utf-8')):
            path = os.path.join(src, 'files', r['file'])
            if r['status'] != 'ok' or r['your_judgment'].strip().lower() == 'wrong' or not os.path.exists(path):
                continue
            shutil.copyfile(path, os.path.join(out, r['file']))
            found[N.KEPT.get(r['id'], r['id'])] = [r['file'], r.get('source') or r['page'], r.get('credit', ''), r.get('licence', ''), r.get('licence_url', '')]
    return found


THUMB = 112  # pixels wide; `SMALL` in app/src/v3lib.ts
PROCESSORS = set(G.CONFIG.get('money_processors', {}))  # platforms that pass gifts on while the campaigns report the original donor: a gift to one is counted where it went
NAMED_GROUP = 5001  # dollars in and out: a group outside v3-gifts.json is named only from here up, as in the network


def candidates(con, seated):
    """[id, name, party, dollars raised, runs, {}, where] for everyone with money, neither a member nor `seated`, who lost a race held since
    SINCE (where: 'Lost') or won one: its body; 'Left' for a seat outside the voting bodies that somebody else has won since, or one they won and then left; 'Elected' for the
    latest winner of an office whose official list of holders ("several") does not name them yet; largest first. The page moves whoever's term is still ahead (names.json, terms_start).
    runs: as in statewide(), races already held first."""
    sits, several = seated_together(con)
    last = dict(con.execute("SELECT e.office_id, MAX(e.cycle) FROM election e JOIN candidacy c ON c.election_id = e.id WHERE c.result LIKE 'won%' GROUP BY 1"))
    raised, out = dict(con.execute('SELECT politician_id, ROUND(SUM(amount)) FROM contribution GROUP BY 1')), {}
    for pid, name, mid, party, office, body, district, cyc, result, votes, src, oid in con.execute("""
            SELECT p.id, p.name, p.member_id, c.party, o.name, o.body, o.district, e.cycle, c.result, c.votes, c.result_source, o.id
            FROM candidacy c JOIN election e ON e.id = c.election_id JOIN office o ON o.id = e.office_id JOIN politician p ON p.id = c.politician_id
            ORDER BY NOT (c.result LIKE 'won%' OR c.result LIKE 'lost%'), e.cycle DESC, c.votes IS NULL, o.name"""):
        if not mid and pid not in seated and raised.get(pid, 0) > 0:
            p = out.setdefault(pid, [pid, name, party, raised[pid], [], {}, ''])
            run = [office + (', district ' if district[:1].isdigit() else ', ') * bool(district) + district, cyc, result, votes, src or '']
            if run not in p[4]:
                p[4].append(run)
            if cyc >= SINCE and result.startswith(('won', 'lost')) and p[6] in ('', 'Lost'):
                left = body not in (*G.BODIES, 'statewide') and cyc < (max(last.values()) if office in several else last[oid]) and pid not in sits or 'then left' in result
                p[6] = 'Lost' if result.startswith('lost') or left and p[6] else 'Left' if left else 'Elected' if office in several and pid not in sits else body
    return sorted((p for p in out.values() if p[6]), key=lambda p: -p[3])


def flows(web):
    """What the money web needs beyond v3-gifts.json (web), from every itemised payment to a registered committee (network_flow):
      ran       candidates()
      donors    [[id, name, kind, to members, to statewide, to ran], ...] for each donor not named in web; the lists as in `more`
      ran_to    {donor id named in web: [[index into ran, dollars], ...]}
      flow      {donor id: [to groups, to other campaigns, to ballot measures, received]}. Its own payments only, one step. Not counted: payments
                to a payment processor (PROCESSORS), to itself (a company and its PAC are one donor where their gifts are counted together) or to a member of its own family of groups.
                received: -1 for a group that does not report here, null where it does not apply
      small     {industry id: [donors, to members, to statewide, to ran, flow]}: those too small to be named, one total for each kind
      within    {industry id: dollars paid from one group of that kind to another}, which a kind's own totals leave out
      owner     {network node id: donor id} where the two differ; industry, industries: as in web, for the donors added here
      years, months  ['YYYY', ...] and ['YYYY-MM', ...], each with a file of its own, v3-year-<year>.json or v3-month-<month>.json: the same donors, with only what was
                given then. The page adds up the few files that make the range a reader picked:
                people [id], raised [dollars], to {donor id: [[index into people, dollars], ...]}, flow, small {industry id: [donors, to, flow]} and within
                as above, edges [dollars for each edge of network/graph.json, in its order]
    Returns that, and {year or month: its file}."""
    con = sqlite3.connect(G.DB)
    con.row_factory = sqlite3.Row
    members, name = {m: i for i, m in enumerate(web['members'])}, namer(con)
    won = {p[0]: i for i, p in enumerate(web['statewide']) if any(r[2].startswith('won') for r in p[4])}
    ran = candidates(con, won)
    faces = {**{p[0]: ('r', i) for i, p in enumerate(ran)}, **{p: ('s', i) for p, i in won.items()}, **{m: ('m', i) for m, i in members.items()}}
    known = {f for f, to in web['gifts'].items() if to} | {f[0] for f in web['more']} | {f for f, to in web['gave'].items() if any(i in won.values() for i, _ in to)}
    filed = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(D, 'funder', '*.json'))}
    load = lambda name, none: json.load(open(p, encoding='utf-8')) if os.path.exists(p := os.path.join(D, 'network', name)) else none  # no filings loaded: an empty web
    parent = {c['id']: f for f, cs in load('funded_by.json', {}).items() for c in cs}
    family = load('families.json', {'of': {}})['of']
    nodes = {n['id']: n for n in con.execute('SELECT * FROM network_node')}
    kinds = dict(con.execute('SELECT id, kind FROM funder'))
    label = dict(con.execute('SELECT funder_id, industry_id FROM funder_industry'))
    industries = dict(con.execute('SELECT id, name FROM industry'))

    def bubble(n):
        ids = [i for i in (n['id'], parent.get(n['id']), n['funder_id']) if i]
        return next((i for i in ids if i in known), None) or parent.get(n['id']) or n['funder_id'] or n['id']
    owner = {i: bubble(n) for i, n in nodes.items()}
    held = defaultdict(list)
    for i, d in owner.items():
        held[d].append(nodes[i])
    KIND = {'person': 'individual', 'committee': 'political committee', 'organisation': 'business or organisation'}
    kind = lambda d: kinds.get(d) or KIND[held[d][0]['kind']]
    tag = {d: web['industry'].get(d) or next((label[i] for n in [{'id': d, 'funder_id': d}, *held[d]] for i in (n['id'], n['funder_id']) if i in label), None) for d in {*held, *kinds}}
    bucket = lambda d: tag.get(d) or {'individual': 'people', 'political committee': 'committees'}.get(kind(d), 'none')
    of_family = lambda d: {family[i] for i in (d, *(n['id'] for n in held[d])) if i in family}

    SMALL = 'small'  # people the filings or the network list only as one total

    def tally(gifts, payments):
        gave, flow, got, within = defaultdict(lambda: defaultdict(float)), defaultdict(lambda: [0.0] * 3), defaultdict(float), defaultdict(float)
        for f, p, x in gifts:
            if p in faces:
                gave[SMALL if f == N.SMALL else f][faces[p]] += x
        for from_id, to_id, x in payments:
            a, b = nodes.get(from_id), nodes[to_id]
            d, e = owner[a['id']] if a else SMALL, owner[b['id']]
            if d == e or b['code'] in PROCESSORS or a and a['politician_id'] and a['politician_id'] == b['politician_id'] or a and of_family(d) & of_family(e):
                continue
            if b['ctype'] == 'referendum':
                flow[d][2] += x
            elif b['ctype'] in GROUPS:
                flow[d][0] += x
                got[e] += x
                if (bucket(d) if a else 'people') == bucket(e):
                    within[bucket(e)] += x
            elif b['politician_id'] not in faces:  # a candidate with no face here, or an inauguration
                flow[d][1] += x
        return gave, flow, got, within
    gave, flow, got, within = tally(con.execute('SELECT funder_id, politician_id, SUM(amount) FROM contribution GROUP BY 1, 2'), con.execute('SELECT from_id, to_id, total FROM network_flow'))

    def received(d, got=got):
        if kind(d) == 'individual' or any(n['ctype'] in ('candidate', 'referendum') for n in held[d]):
            return None
        return round(got[d]) if any(n['ctype'] in GROUPS and n['code'] for n in held[d]) else -1
    side = lambda t, w: sorted(([i, round(x)] for (v, i), x in t.items() if v == w and round(x) > 0), key=lambda e: -e[1])
    shown_as = lambda d: name(d) if d in kinds else next((n['name'] for n in held[d] if n['code']), held[d][0]['name'])
    donors, ran_to, out, small, count = [], {}, {}, defaultdict(lambda: [defaultdict(float), [0.0] * 4]), defaultdict(int)
    for d in sorted({*gave, *flow, *got}):
        t, w = gave[d], flow[d]
        total = sum(t.values()) + sum(w) + got[d]
        if d != SMALL and (d in known or d in filed or total >= (NAMED_FROM if kind(d) == 'individual' else NAMED_GROUP)):
            out[d] = [*(round(x) for x in w), received(d)]
            if d not in known:
                donors.append([d, shown_as(d), kind(d), side(t, 'm'), side(t, 's'), side(t, 'r')])
            elif side(t, 'r'):
                ran_to[d] = side(t, 'r')
            continue
        k = 'people' if d == SMALL else bucket(d)
        count[k] += d != SMALL
        for who, x in t.items():
            small[k][0][who] += x
        small[k][1] = [a + b for a, b in zip(small[k][1], (*w, got[d]))]
    # Every dollar given to someone with a face, and every dollar to groups, is in exactly one place.
    pairs = [*(x for es in web['gifts'].values() for _, x in es), *(x for es in web['gave'].values() for i, x in es if i in won.values()), *(x for f in web['more'] for es in f[3:] for _, x in es),
             *(x for es in ran_to.values() for _, x in es), *(x for f in donors for es in f[3:] for _, x in es), *(x for t, _ in small.values() for x in t.values())]
    due = sum(x for p, x in con.execute('SELECT politician_id, SUM(amount) FROM contribution GROUP BY 1') if p in faces)
    assert abs(sum(pairs) - due) < 5000, (sum(pairs), due)
    assert abs(sum(f[0] for f in out.values()) + sum(w[0] for _, w in small.values()) - sum(got.values())) < 5000
    added = {d[0]: tag[d[0]] for d in donors if tag.get(d[0])}

    # One year or month at a time: whoever is named above is named here, so a donor keeps its name and place whatever the period.
    graph, at = load('graph.json', {'nodes': [], 'edges': []}), {who: i for i, who in enumerate(faces.values())}

    gifts_in, paid_in = defaultdict(list), defaultdict(list)  # by month
    for m, *row in con.execute('SELECT substr(date, 1, 7), funder_id, politician_id, SUM(amount) FROM contribution GROUP BY 1, 2, 3'):
        gifts_in[m].append(row)
    for m, *row in con.execute('SELECT month, from_id, to_id, total FROM network_flow_month'):
        paid_in[m].append(row)

    def one_period(period):
        gifts, payments = ([row for m, rows in of.items() if m.startswith(period) for row in rows] for of in (gifts_in, paid_in))
        gave, flow, got, within = tally(gifts, payments)
        to = lambda t: sorted(([at[who], round(x)] for who, x in t.items() if round(x)), key=lambda e: -e[1])  # below zero: refunded more than given then; addPeriods (v3flow.ts) needs it and never draws it
        rest, count = defaultdict(lambda: [defaultdict(float), [0.0] * 4]), defaultdict(int)
        for d in sorted({*gave, *flow, *got} - {*out}):  # in one order, so the same data always writes the same file
            k = 'people' if d == SMALL else bucket(d)
            count[k] += d != SMALL
            for who, x in gave[d].items():
                rest[k][0][who] += x
            rest[k][1] = [a + b for a, b in zip(rest[k][1], (*flow[d], got[d]))]
        paid, sums = defaultdict(float), defaultdict(float)
        for a, b, x in payments:
            paid[a, b] += x
        for _, p, x in gifts:
            sums[p] += x
        ids = [n['id'] for n in graph['nodes']]
        return {'people': list(faces), 'raised': [round(sums.get(p, 0)) for p in faces], 'to': {d: to(gave[d]) for d in out if d in gave and to(gave[d])},
                'flow': {d: [*(round(x) for x in flow[d]), received(d, got)] for d in out if any(flow[d]) or got[d] or d in gave}, 'within': {k: round(x) for k, x in within.items()},
                'small': {k: [count[k], to(t), [round(x) for x in w]] for k, (t, w) in rest.items()}, 'edges': [round(paid.get((ids[a], ids[b]), 0)) for a, b, *_ in graph['edges']]}
    months = sorted({*gifts_in, *paid_in})  # in a small place a month may hold gifts to groups and none to a candidate
    by_year, by_month = {y: one_period(y) for y in sorted({m[:4] for m in months})}, {m: one_period(m) for m in months}
    # The years add up to the whole period, and so do the months, for each donor, politician and payment.
    whole = {d: (sum(gave[d].values()), *flow[d], got[d]) for d in out}
    for parts in (by_year.values(), by_month.values()):
        slack = len(parts)  # dollars: each period's figure is rounded on its own
        for d, all_ in whole.items():
            of = [(sum(x for _, x in f['to'].get(d, [])), *f['flow'].get(d, [0, 0, 0, 0])[:3], (lambda x: 0 if x in (None, -1) else x)(f['flow'].get(d, [0, 0, 0, 0])[3])) for f in parts]
            assert all(abs(sum(v[i] for v in of) - (all_[i] if i < 4 or received(d) not in (None, -1) else 0)) <= slack * (1 + len(gave[d])) for i in range(5)), (d, all_, of)
        for i, p in enumerate(faces):
            assert abs(sum(f['raised'][i] for f in parts) - sum(x for t in gave.values() for w, x in t.items() if w == faces[p])) <= slack, p
        for i, e in enumerate(graph['edges']):
            assert abs(sum(f['edges'][i] for f in parts) - e[2]) <= slack, e
        for k, (t, w) in small.items():
            assert abs(sum(sum(x for _, x in f['small'][k][1]) + sum(f['small'][k][2]) for f in parts if k in f['small']) - sum(t.values()) - sum(w)) <= slack * (1 + len(t)), k
    return {'years': list(by_year), 'months': months, 'ran': ran, 'donors': donors, 'ran_to': ran_to, 'flow': out, 'within': {k: round(x) for k, x in within.items()}, 'owner': {i: d for i, d in owner.items() if i != d and d in out},
            'small': {k: [count[k], side(t, 'm'), side(t, 's'), side(t, 'r'), [round(x) for x in w]] for k, (t, w) in small.items()},
            'industry': added, 'industries': {i: industries[i] for i in {*added.values(), *(k for k in small if k in industries)}},
            'stated': sorted(f for f, in con.execute("SELECT funder_id FROM funder_industry WHERE basis LIKE '%declared.csv'") if f in out)}, {**by_year, **by_month}


def thumbnails():
    """A small copy of every portrait and logo, as wide as a face in a list needs on a sharp screen: <folder>/small/<file>.webp."""
    from PIL import Image
    for folder in ('photos', 'pictures'):
        out = os.path.join(D, folder, 'small')
        os.makedirs(out, exist_ok=True)
        for name in os.listdir(os.path.join(D, folder)):
            if name != 'small':
                with Image.open(os.path.join(D, folder, name)) as im:
                    im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
                    im.thumbnail((THUMB, THUMB * 2))
                    im.save(os.path.join(out, name + '.webp'), quality=80, method=6)


def quarters():
    """{first: 'YYYY-Q', of: {politician id: [dollars in each quarter from there on]}}: when each politician's money came in."""
    con = sqlite3.connect(G.DB)
    place = lambda d: int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3
    if not tables.holds(con, 'contribution'):
        return {'first': '', 'of': {}}
    first, last = (place(d) for d in con.execute('SELECT MIN(date), MAX(date) FROM contribution').fetchone())
    of = defaultdict(lambda: [0.0] * (last - first + 1))
    for p, month, x in con.execute('SELECT politician_id, substr(date, 1, 7), SUM(amount) FROM contribution GROUP BY 1, 2'):
        of[p][place(month) - first] += x
    return {'first': f'{first // 4}-{first % 4 + 1}', 'of': {p: [round(x) for x in xs] for p, xs in of.items()}}


if __name__ == '__main__':
    bills, index, days = build()
    for b in bills.values():
        for r in b['rolls'].values():  # the counted votes are the roll call's own totals
            assert (len(r['votes']['Y']), len(r['votes']['N'])) == (r['yeas'], r['nays']), (b['number'], r)
            assert [sum(c) for c in zip(*r['by_party'].values())] in ([r['yeas'], r['nays']], []), (b['number'], r)
    os.makedirs(os.path.join(D, 'v3', 'bill'), exist_ok=True)
    for k, b in bills.items():
        json.dump({f: v for f, v in b.items() if f != 'id'}, open(os.path.join(D, 'v3', 'bill', k + '.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    web, coms, pols = gifts(), committees(), politicians()
    more, periods = flows(web)
    pics = pictures()
    thumbnails()
    assert all(c in coms for b in bills.values() for c in b['referred'])
    assert all(t > 0 for to in web['gifts'].values() for _, t in to[:1])
    for name, data in (('v3-bills.json', index), ('v3-days.json', days), ('v3-gifts.json', web), ('v3-flows.json', more), ('v3-committees.json', coms), ('v3-politicians.json', pols), ('v3-offices.json', offices()), ('v3-pictures.json', pics), ('v3-quarters.json', quarters()), ('v3-ran.json', {'statewide': web.get('statewide', []), 'ran': more['ran']}), *((f"v3-{'year' if len(p) == 4 else 'month'}-{p}.json", f) for p, f in periods.items())):
        json.dump(data, open(os.path.join(D, name), 'w', encoding='utf-8'), separators=(',', ':'))
        print(name, os.path.getsize(os.path.join(D, name)), 'bytes')
    con = sqlite3.connect(G.DB)
    views.build(con, N.KEPT, con.execute('SELECT office, since, politician_id, name FROM office_term ORDER BY since, rowid').fetchall())
    transparency.write(G.ID)
    pack.pack(G.ID)
    print(len(bills), 'bills;', sum(1 for b in bills.values() if b['patron'] and b['patron']['id']), 'with a chief patron matched;',
          sum(1 for b in bills.values() if b['summary']), 'with a summary;', sum(len(b['rolls']) for b in bills.values()), 'roll calls;',
          len(web['gifts']), 'donors,', sum(len(to) for to in web['gifts'].values()), 'donor-member pairs')
