"""Summarise the page data (members with photos, money and direction counts; the largest funders): static/data/us-va/lab.json.
The design lab page that first used it is gone; build/build_v2.py builds on this summary for the site.
Reads only what build/export_json.py and governments/us-va/normalize/build_money.py already wrote; adds no new judgment.
Run: python3 -I build/build_lab.py"""
import glob, json, os, shutil

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app', 'static', 'data', 'us-va')  # shortcut: Virginia is the only government built; the reorg's shared build takes the id as an argument.
load = lambda *p: json.load(open(os.path.join(D, *p), encoding='utf-8'))
PHOTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'samples', '08_rosters', 'raw', 'photos')  # governments/us-va/fetch/roster_fetch.py photos
TOP_FUNDERS = 120  # ponytail: the web shows the largest givers only; raise or page it if the lab becomes the product

def copy_photos():
    """Copy each downloaded official photo to static/data/us-va/photos/<member id>.<ext>; returns {member id: file name}."""
    out = os.path.join(D, 'photos')
    os.makedirs(out, exist_ok=True)
    names = {}
    for path in glob.glob(os.path.join(PHOTOS, '*.*')):
        lis_id, ext = os.path.basename(path).rsplit('.', 1)
        names['va-member-' + lis_id] = 'va-member-' + lis_id + '.' + ext
        shutil.copyfile(path, os.path.join(out, names['va-member-' + lis_id]))
    return names


def build():
    photos = copy_photos()
    directions = [{k: x[k] for k in ('id', 'name', 'side_1', 'side_2')} for x in load('directions.json')['directions']]
    order = {x['id']: i for i, x in enumerate(directions)}
    members, index = [], {}
    for m in load('members.json'):
        page = load('member', m['id'] + '.json')
        dirs = [[0, 0] for _ in directions]
        for x in page['directions']:
            dirs[order[x['id']]] = [len(x['side_1_bills']), len(x['side_2_bills'])]
        path = os.path.join(D, 'money', m['id'] + '.json')
        money = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
        kinds = money and [round(money['by_kind'][k]['total']) for k in ('individuals', 'businesses_and_organisations', 'political_committees')]
        index[m['id']] = len(members)
        members.append({**m, 'photo': photos.get(m['id']), 'dirs': dirs, 'raised': money and round(money['total_raised']), 'kinds': kinds,
                        'top': [[f['id'], f['name'], round(f['total'])] for f in (money['top_funders'][:6] if money else [])]})
    funders = []
    for path in glob.glob(os.path.join(D, 'funder', '*.json')):
        f = json.load(open(path, encoding='utf-8'))
        to = sorted(([index[g['member_id']], round(g['total'])] for g in f['gave_to'] if g['member_id'] in index), key=lambda e: -e[1])
        funders.append({'id': f['id'], 'name': f['name'], 'kind': f['kind'], 'total': sum(t for _, t in to), 'to': to})
    funders.sort(key=lambda f: -f['total'])
    period = next(load('money', m['id'] + '.json')['period'] for m in members if m['raised'] is not None)
    return {'directions': directions, 'members': members, 'funders': funders[:TOP_FUNDERS], 'funders_total': len(funders), 'period': period}

if __name__ == '__main__':
    lab = build()
    assert len(lab['members']) == len(load('members.json')) and all(len(m['dirs']) == len(lab['directions']) for m in lab['members'])
    assert all(f['total'] == sum(t for _, t in f['to']) and f['to'] for f in lab['funders'])
    out = os.path.join(D, 'lab.json')
    json.dump(lab, open(out, 'w', encoding='utf-8'), separators=(',', ':'))
    print(out, os.path.getsize(out), 'bytes;', len(lab['members']), 'members,', len(lab['funders']), 'of', lab['funders_total'], 'funders,', sum(1 for m in lab['members'] if m['photo']), 'photos')
