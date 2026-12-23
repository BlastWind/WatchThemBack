"""Page data for the views beside the main ones. No new judgment: it reshapes what other steps already settled. Writes, under static/data/us-va/:
  v3-ballot.json          every statewide ballot question with the money for and against it, and the local questions' committees (data/ballot/us-va)
  v3/budget/<member>.json the budget changes a member asked for (data/budget/us-va/requests.csv)
  v3-acts.json            what a Governor or an Attorney General did in office beside acting on bills (data/offices/us-va/acts)
  v3-topic-votes.json     {member id: [[topic id, votes toward A, votes toward B], ...]}, for the page of a donor
Run by build_v3.py, after build_network.py and build_v2.py."""
import csv, json, re, sqlite3
from collections import defaultdict
from pathlib import Path

W = Path(__file__).resolve().parents[1]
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
    assert not set(donors) - set(committees), ('a referendum committee without a row in committees.csv', set(donors) - set(committees))
    return {'questions': sorted(questions, key=lambda q: (q['date'], -int(q['id'].rsplit('-', 1)[1])), reverse=True), 'committees': committees}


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


def topic_votes():
    return {p.stem: json.loads(p.read_text(encoding='utf-8'))['topics'] for p in sorted((D / 'v2/member').glob('*.json'))}


def build(con, kept, held):
    sizes = {name: write(name, data) for name, data in (('v3-ballot.json', ballot(con)), ('v3-acts.json', acts(held)), ('v3-topic-votes.json', topic_votes()))}
    asked = budget(kept)
    for i, rows in asked.items():
        write(f'v3/budget/{i}.json', rows)
    print(sizes, f'budget requests: {sum(map(len, asked.values()))} by {len(asked)} members')


assert money('') is None and money('-250000') == -250000 and not OPEN.search('two raters agreed') and OPEN.search('raters disagree, for the user')
