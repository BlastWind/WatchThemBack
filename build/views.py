"""Page data for the views beside the main ones. No new judgment: it reshapes what other steps already settled. Writes, under static/data/us-va/:
  v3-ballot.json          every statewide ballot question with the money for and against it, and the local questions' committees (data/ballot/us-va)
  v3/budget/<member>.json the budget changes a member asked for (data/budget/us-va/requests.csv)
  v3-acts.json            what a Governor or an Attorney General did in office beside acting on bills (data/offices/us-va/acts)
  v3-directions.json      which topics each direction was put on, and the bills that reach it through them
  v3/final/<member>.json  how a member voted on the bills that reach a direction, on final passage
  v3/said/<id>.json       the news and the research about one politician or donor
  v3-laws.json            the sections of the law that the bills changed
  v3-measures.json        what the Issues page lists beside bills: resolutions that only honour someone, ballot questions, executive orders
  v3-topic-votes.json     {member id: [[topic id, votes toward A, votes toward B], ...]}, for the page of a donor
Run by build_v3.py, after build_network.py and build_v2.py."""
import csv, json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(W / 'governments/us-va/normalize'))
import build_db  # noqa: E402
import lis  # noqa: E402

D = W / 'app/static/data/us-va'  # shortcut: Virginia is the only government built, as in build_v3.py
NAMED = 1000  # dollars to one committee: a person below it is not named, as in the network
OPEN = re.compile(r'for the user|neither rater')  # a side that is not settled is not shown as one


def read(path):
    with open(W / path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def write(name, data):
    path = D / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
    return path.stat().st_size


def ballot(con):
    """{questions: [{id, date, ..., committees: [code, ...]}] latest first, committees: {code: {..., side: 'yes' | 'no' | '', donors: [[id, name, dollars]], people}}}.
    One committee can work on several questions: its money is shown whole on each and never added up across them."""
    keep = ('id', 'date', 'title', 'question_text', 'explanation', 'what_yes_does', 'what_no_does', 'result', 'resolution_numbers', 'text_source', 'result_source', 'note')
    donors, people, total = defaultdict(list), defaultdict(float), defaultdict(float)
    for to, giver, name, kind, x in con.execute("""SELECT b.code, f.from_id, a.name, a.kind, f.total FROM network_flow f JOIN network_node b ON b.id = f.to_id
            LEFT JOIN network_node a ON a.id = f.from_id WHERE b.ctype = 'referendum' ORDER BY f.total DESC"""):
        total[to] += x
        if name is None or (kind == 'person' and x < NAMED):
            people[to] += x
        else:
            donors[to].append([giver, name, round(x)])
    ruled = {r['code']: {'side': r['value'].replace('unsettled', 'not found'), 'basis': r['decided_by'] if r['value'] != 'unsettled' else 'neither rater found it; ' + r['decided_by'], **dict([r['corrects'].split('=', 1)] if r['corrects'] else [])} for r in read('data/ballot/us-va/decided.csv')}
    committees = {r['code']: {'name': r['name'], 'questions': [q for q in r['question_id'].split(';') if q], 'local': r['local_question'], 'side': '' if OPEN.search(r['basis']) else r['side'].replace('not found', ''),
                              'basis': r['basis'], 'source': r['source_url'], 'quote': r['quote'], 'raised': round(total[r['code']]), 'donors': donors[r['code']], 'small': round(people[r['code']]),
                              'years': [r['first_month'][:4], r['last_month'][:4]]} for r in ({**r, **ruled.get(r['code'], {})} for r in read('data/ballot/us-va/committees.csv'))}
    topics, known = defaultdict(list), {r[0] for r in con.execute('SELECT id FROM topic')}
    for r in read('data/axes/amendments/ballot.csv') + read('data/axes/ballot_2/ballot.csv') + read('data/axes/decided/ballot.csv'):  # what each question is about (raters/new_topics.py)
        assert r['topic_id'] in known, r
        topics[r['question_id']].append([r['topic_id'], r['end'], r['centrality'], r['reason']])
    questions = [{**{k: q.get(k) or '' for k in keep}, 'topics': topics[q['id']], 'yes': int(q['yes_votes'] or 0) or None, 'no': int(q['no_votes'] or 0) or None,
                  'committees': sorted((c for c, x in committees.items() if q['id'] in x['questions']), key=lambda c: -committees[c]['raised'])} for q in read('data/ballot/us-va/questions.csv')]
    assert all(q in {x['id'] for x in questions} for c in committees.values() for q in c['questions'])
    for r in read('data/ballot/us-va/local_match/matches.csv'):  # raters/local_groups.py
        committees[r['code']]['questions'].append(r['question_id'])
    local = [{**dict.fromkeys(keep, ''), 'id': q['id'], 'date': q['date'], 'title': q['title'], 'place': q['place'], 'question_text': q['question_text'], 'result': q['result'], 'result_source': q['url'], 'topics': [],
              'yes': int(q['yes_votes'] or 0) or None, 'no': int(q['no_votes'] or 0) or None, 'committees': sorted((c for c, x in committees.items() if q['id'] in x['questions']), key=lambda c: -committees[c]['raised'])}
             for q in read('data/ballot/us-va/local.csv')]
    assert {q for c in committees.values() if c['local'] for q in c['questions']} <= {q['id'] for q in local}
    assert not set(donors) - set(committees), ('a referendum committee without a row in committees.csv', set(donors) - set(committees))
    return {'questions': sorted(questions, key=lambda q: (q['date'], -int(q['id'].rsplit('-', 1)[1])), reverse=True), 'local': [q for q in local if q['committees']], 'committees': committees}


def money(x):
    return round(float(x)) if x else None


def budget(kept):
    """{member id: [[session, bill, item, number, title, explanation, first fiscal year, dollars, dollars the year after, address], ...]}, latest first.
    Dollars are None where the request changes words only."""
    out = defaultdict(list)
    for r in read('data/budget/us-va/requests.csv'):
        if r['member_id']:
            i = f"va-member-{r['member_id']}"
            out[kept.get(i, i)].append([r['session'], r['budget_bill'], r['item'], r['request_number'], r['title'], r['explanation'], r['year_1'], money(r['dollars_year_1']), money(r['dollars_year_2']), r['url']])
    return {i: sorted(rows, key=lambda r: r[0], reverse=True) for i, rows in out.items()}


def acts(held):
    """{politician id: {orders, clemency, opinions, cases}}: each list only for the holder of the office in whose name it was done. held: build_politicians.terms()."""
    names, out = {}, defaultdict(dict)
    for office, since, pid, name in held:
        names[office, name] = pid
    now = {office: pid for office, _, pid, _ in held}  # oldest first, so the last one holds it now
    base = 'data/offices/us-va/acts/'
    put = lambda kind, office, column, rows, shape: [out[names[office, r[column]]].setdefault(kind, []).append(shape(r)) for r in rows if (office, r[column]) in names]
    put('orders', 'Governor', 'governor', read(base + 'orders.csv'), lambda r: [r['number'], r['kind'], r['date'], r['title'], r['url']])
    put('clemency', 'Governor', 'governor', read(base + 'clemency.csv'), lambda r: [r['year'], r['kind'], int(r['count']), r['url']])
    put('opinions', 'Attorney General', 'attorney_general', read(base + 'opinions.csv'), lambda r: [r['number'], r['date'], r['asked_by'], r['subject'], r['url']])
    out[now['Attorney General']]['cases'] = [[r['case'], r['document'], r['url']] for r in read(base + 'cases.csv')]  # the office's list has no dates, so it cannot be split by holder
    for x in out.values():
        for kind in ('orders', 'opinions'):
            x.get(kind, []).sort(key=lambda r: r[2 if kind == 'orders' else 1], reverse=True)
    return out


def said():
    """{politician or donor id: {news: [[date, outlet, headline, address, about, quote, judge, summary?], ...] newest first, known: what was researched about it}}: one small entry for each,
    so a page does not load everyone's. An article found by both searches is kept as the news file has it."""
    page = lambda name: json.loads((D / name).read_text(encoding='utf-8')) if (D / name).exists() else {}
    news, found = page('news.json'), page('evidence.json')
    out = {i: {'news': items} for i, items in news.items()}
    for i, items in found.get('members', {}).items():
        both = [*[[x['date'], x['outlet'], x['headline'], x['url'], x['about'], '', '', x.get('summary') or ''] for x in items], *reversed(news.get(i, []))]
        once = {re.sub('/$', '', x[3]): x for x in both}
        out[i] = {'news': sorted(once.values(), key=lambda x: x[0], reverse=True)}
    for i, x in found.get('funders', {}).items():
        out.setdefault(i, {'news': []})['known'] = x
    return out


def topic_votes():
    return {p.stem: json.loads(p.read_text(encoding='utf-8'))['topics'] for p in sorted((D / 'v2/member').glob('*.json'))}


def directions(con):
    """{direction id: [[topic id, side its end A stands on (1 or 2), bills toward side 1, bills toward side 2], ...]}, the topic with most bills first.
    A bill reaches a direction as in export_json.direction_votes: through the end of its main topic, and not when its topics put it on both sides."""
    sides, rows = defaultdict(set), []
    for key, topic, end, d, a in con.execute("""SELECT b.key, a.topic_id, a.end, d.direction_id, d.end_a_side FROM assignment a JOIN topic_direction d ON d.topic_id = a.topic_id
            JOIN bill b ON b.id = a.bill_id WHERE a.centrality = 'main' AND a.end IN ('A', 'B') ORDER BY b.session DESC, b.id"""):
        side = a if end == 'A' else 3 - a
        sides[key, d].add(side)
        rows.append((key, topic, d, side))
    out = {d: {} for d, in con.execute('SELECT id FROM direction ORDER BY id')}
    for topic, d, a in con.execute('SELECT topic_id, direction_id, end_a_side FROM topic_direction'):
        out[d][topic] = [topic, a, [], []]
    for key, topic, d, side in dict.fromkeys(rows):
        if len(sides[key, d]) == 1:
            out[d][topic][1 + side].append(key)
    return {d: sorted(ts.values(), key=lambda t: (-len(t[2]) - len(t[3]), t[0])) for d, ts in out.items()}


def final_votes(con, placed):
    """{member id: {'Y': [bill, ...], 'N': [...]}}: the last final passage vote on each bill that reaches a direction."""
    keys, last = {k for ts in placed.values() for t in ts for k in t[2] + t[3]}, defaultdict(dict)
    for member, key, vote in con.execute("""SELECT v.member_id, b.key, v.vote FROM roll_call r JOIN member_vote v ON v.roll_call_id = r.id JOIN bill b ON b.id = r.bill_id
            WHERE r.stage = 'final passage' AND v.vote IN ('Y', 'N')"""):
        if key in keys:
            last[member][key] = vote
    return {m: {v: [k for k, x in votes.items() if x == v] for v in 'YN'} for m, votes in last.items()}


def laws(con):
    """{total: sections in the law, titles: [[number, name], ...], sections: [[section, heading, index of its title, chapter, address, [bill, ...]], ...]}: only the sections a bill we list changed."""
    if not con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'bill_law'").fetchone()[0]:
        return None
    small = lambda s: re.sub(r'\b(And|Of|The|To|In|For|Or)\b', lambda m: m[0].lower(), s.title()) if s.isupper() else s  # a few names are printed in capitals
    order = lambda s: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s)]
    changed = defaultdict(list)
    for law, key in con.execute('SELECT DISTINCT l.law_id, b.key FROM bill_law l JOIN bill b ON b.id = l.bill_id ORDER BY b.session DESC, b.id'):
        changed[law].append(key)
    rows = sorted((r for r in con.execute('SELECT id, section, heading, title_num, title_name, chapter_name, url FROM law') if r[0] in changed), key=lambda r: order(r[1]))
    titles = list(dict.fromkeys((r[3], small(r[4])) for r in rows))
    at = {n: i for i, (n, _) in enumerate(titles)}
    assert len(at) == len(titles), 'one title under two names'
    return {'total': con.execute('SELECT COUNT(*) FROM law').fetchone()[0], 'titles': titles, 'sections': [[s, heading, at[n], small(chapter or ''), url, changed[i]] for i, s, heading, n, _, chapter, url in rows]}


def reach(con):
    """The files of the Directions and Laws pages."""
    placed, law = directions(con), laws(con)
    votes = final_votes(con, placed)
    for m, x in votes.items():
        write(f'v3/final/{m}.json', x)
    return {'v3-directions.json': write('v3-directions.json', placed), **({'v3-laws.json': write('v3-laws.json', law)} if law else {}), 'members with final votes': len(votes)}


def honors():
    """[(id, session, number, title, row, history lines)] of the resolutions that only honour someone. lis.bills() leaves them out: their votes and patrons count toward
    nothing. A number carried over to a later file with the same title is one resolution; the House used some numbers twice in one term, for two."""
    out, home = [], {}
    for s in lis.FILES:
        lines = None
        for r in lis.rows(s, 'Bills.csv'):
            n, title = lis.number(r['Bill_id']), ' '.join(r['Bill_description'].split())
            if n[:2] in ('HB', 'SB') or not lis.CEREMONY.match(title):
                continue
            lines = lines if lines is not None else lis._lines(s)
            term = (lis.SAME_TERM.get(s, s), n, title)
            if term in home:
                out[home[term]] = (*out[home[term]][:4], r, lines.get(n, []))
            else:
                home[term] = len(out)
                out.append((f'honor-{s}-{n}', s, n, title, r, lines.get(n, [])))
    return out


def measures(con, questions, local, committees):
    """What the Issues page lists beside bills and resolutions: {rows, axes}. rows have the shape of v3-bills.json's, then the kind (honor, ballot, order), the address
    (without http: a page of ours) a note and, for a question with campaign groups, the money raised for yes and for no; the session of a question or an order is its year. axes: {direction id: [[topic, side of end A, toward side 1, toward side 2]]},
    as in v3-directions.json, for these alone. No member voted on them, so nothing here reaches where a member stands."""
    base, topics, routine, subjects = 'data/axes/measures/', defaultdict(list), {}, defaultdict(list)
    for run in ('', 'local/'):  # raters/measures.py
        for r in read(base + run + 'placements.csv'):
            topics[r['id']].append([r['topic_id'], r['end'], r['centrality']])
        routine.update({r['id']: r['kind'] for r in read(base + run + 'routine.csv')})
        for r in read(base + run + 'subjects.csv'):
            subjects[r['id']].append(r['subject_id'])
    decided = defaultdict(list)
    for r in read(base + 'decided.csv'):  # a decision replaces whatever the raters said of that measure
        decided[r['id']].append(r)
    for i, rs in decided.items():
        topics[i], kind = [[r['topic_id'], r['end'], 'main'] for r in rs if r['topic_id']], rs[0]['routine']
        routine.pop(i, None)
        if kind:
            routine[i] = kind
    for i, kind in routine.items():
        if kind == 'honor' and 'honors' not in subjects[i]:
            subjects[i].append('honors')
    for q in questions:
        if q['topics']:
            topics[q['id']] = [t[:3] for t in q['topics']]
    known = {r[0] for r in con.execute('SELECT id FROM topic')}
    assert all(t[0] in known for ts in topics.values() for t in ts)

    def row(i, name, title, outcome, by, date, session, kind, href, note='', what=None):
        on = sorted({t: e for t, e, _ in topics[i]}.items())
        return [i, name, title, outcome, None, by, [t for t, _ in on], None, None, date, session, '', None if on else what or routine.get(i), ''.join(e[0] for _, e in on), [] if on else subjects[i], kind, href, note]
    raised = lambda q: [sum(committees[c]['raised'] for c in q['committees'] if committees[c]['side'] == side) for side in ('yes', 'no')]
    share = lambda y, n: f'{100 * y / (y + n):.0f}% yes' if y and n else ''
    rows = []
    for i, s, n, title, r, lines in honors():
        outcome = build_db.resolution_outcome([(d, x) for d, x, *_ in lines])[0]
        rows.append(row(i, lis.label(s, n), title, outcome, lis.chief({'row': r, 'file': s, 'number': n})[1], day_of(r['Introduction_date']), s, 'honor', lis.bill_url(s, n), what='honor'))
        rows[-1][14] = ['honors']
    for q in questions:
        struck = q['note'].startswith('Not in force')
        rows.append(row(q['id'], 'Ballot question', q['title'], q['result'] + ' by voters' + (', then struck down in court' if struck else ''), '', q['date'], q['date'][:4], 'ballot', 'ballot/' + q['id'], share(q['yes'], q['no'])))
        rows[-1].append(raised(q) if q['committees'] else None)
    paid = {q['id']: q for q in local}
    for r in read('data/ballot/us-va/local.csv'):
        y, n = int(r['yes_votes'] or 0), int(r['no_votes'] or 0)
        rows.append(row(r['id'], 'Ballot question, ' + r['place'], r['title'] + ': ' + r['question_text'], r['result'] and r['result'] + ' by voters', '', r['date'], r['date'][:4], 'ballot', 'ballot/' + r['id'] if r['id'] in paid else r['url'], share(y, n)))
        if r['id'] in paid:
            rows[-1].append(raised(paid[r['id']]))
    for r in read('data/offices/us-va/acts/orders.csv'):
        i = f"us-va-order-{r['governor'].split()[-1].lower()}-{'eo' if r['kind'] == 'executive order' else 'ed'}-{r['number']}-{r['date']}"  # raters/measures.py, order_id
        rows.append(row(i, f"{r['kind'].capitalize()} {r['number']}", r['title'], 'signed', 'Governor ' + r['governor'], r['date'], r['date'][:4], 'order', r['url']))
    ids = {r[0] for r in rows}
    assert len(ids) == len(rows) and not {*topics, *routine, *subjects} - ids, sorted({*topics, *routine, *subjects} - ids)[:5]

    sides, axes = defaultdict(set), {}
    tags = defaultdict(list)
    for t, d, a in con.execute('SELECT topic_id, direction_id, end_a_side FROM topic_direction ORDER BY direction_id, topic_id'):
        tags[t].append((d, a))
    placed = list(dict.fromkeys((i, t, d, a if e == 'A' else 3 - a, a) for i, ts in topics.items() for t, e, c in ts if c == 'main' and e in 'AB' for d, a in tags[t]))
    for i, _, d, side, _ in placed:
        sides[i, d].add(side)
    for i, t, d, side, a in placed:
        if len(sides[i, d]) == 1:  # as for a bill: one its issues put on both sides is on neither
            axes.setdefault(d, {}).setdefault(t, [t, a, [], []])[1 + side].append(i)
    return {'rows': rows, 'axes': {d: list(ts.values()) for d, ts in axes.items()}}


def day_of(d):
    y, m, day = build_db.mdy(d)
    return f'{y:04d}-{m:02d}-{day:02d}' if y else ''


def build(con, kept, held):
    print(reach(con))
    questions = ballot(con)
    sizes = {name: write(name, data) for name, data in (('v3-ballot.json', questions), ('v3-measures.json', measures(con, questions['questions'], questions['local'], questions['committees'])), ('v3-acts.json', acts(held)), ('v3-topic-votes.json', topic_votes()))}
    for i, x in said().items():
        write(f'v3/said/{i}.json', x)
    asked = budget(kept)
    for i, rows in asked.items():
        write(f'v3/budget/{i}.json', rows)
    print(sizes, f'budget requests: {sum(map(len, asked.values()))} by {len(asked)} members')


assert money('') is None and money('-250000') == -250000 and not OPEN.search('two raters agreed') and OPEN.search('raters disagree, for the user')
