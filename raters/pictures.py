"""Pictures of politicians and logos of organisations for any government (the user, 2026-12-22; data/pictures/us-va/METHOD.md).

  "$(uv tool dir)/hound-mcp/bin/python" -I raters/pictures.py <government> people|logos|sheets|apply|check [round]

  people   everyone with a face on the site and no legislature photo: the state's own portrait, else the free picture
           of the person's Wikipedia page, with its author and licence -> people.csv
  logos    the home page of each site already on file as a donor's own, and the pictures it calls its logo -> sites.csv, candidates.csv
  sheets   one numbered sheet per donor for the rater -> rate/input.csv
  (raters/raters.py prep and final, raters/run_claude.py, on method/spec.json, which sheets writes: one rater, the user's choice)
  apply    -> logos.csv, the pictures published

Every request goes through raters/pages.py: our own client name, robots.txt first, at most five requests a second to a site, a refusal
is final. The pictures belong to others and stay out of git (files/). Campaign photos are left out (the user, 2026-12-22).
"""
import collections, datetime, hashlib, html, io, json, re, sqlite3, subprocess, sys, threading, warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "raters"), str(W / "build")]
import government as G  # noqa: E402
import pages as P  # noqa: E402
from raters import read, write  # noqa: E402
from search import no_contacts  # noqa: E402

OUT, DATA, MONEY = G.data("pictures"), G.PAGE, G.data("money") / "industry"
ROUND = sys.argv[2] if len(sys.argv) > 2 else ""  # "2": a later round judges only the groups no earlier one did, in rate_2/
RATE = OUT / f"rate{'_' + ROUND if ROUND else ''}"
FILES, SHEETS = OUT / "files", RATE / "evidence"
TODAY = datetime.date.today().isoformat()
OFFICIAL = G.CONFIG.get("portraits", {})  # {an office the whole place elects: its own page, which shows who holds it}, or {a politician's id: [their official page, the picture on it that someone looked at]}
OFFICE = G.CONFIG.get("offices_in_words", {})  # {office: how Wikipedia writes it, a pattern}: a page that does not name it is about somebody else
MEMBER = {b["name"]: b["member"] for b in G.NAMES["bodies"]}
FREE = re.compile(r"^(cc0|cc[ -]by(-sa)?[ -]\d|public domain|pd\b)", re.I)  # never NC or ND, never "fair use"
SUFFIX = re.compile(r'"[^"]*"|\([^)]*\)|\b(jr|sr|ii|iii|iv)\b\.?|,', re.I)
SHORT = {"timothy": ["Tim"], "kimberly": ["Kim"], "robert": ["Bobby", "Bob", "Rob"], "michael": ["Mike"], "william": ["Bill", "Will"], "joseph": ["Joe"], "christopher": ["Chris"], "daniel": ["Dan"],
         "james": ["Jim"], "thomas": ["Tom"], "richard": ["Rick", "Dick"], "elizabeth": ["Liz"], "jennifer": ["Jen"], "philip": ["Phil"], "matthew": ["Matt"], "nicholas": ["Nick"], "kathleen": ["Kathy"],
         "patrick": ["Pat"], "stephen": ["Steve"], "steven": ["Steve"], "anthony": ["Tony"], "john": ["Jack"], "samuel": ["Sam"], "benjamin": ["Ben"], "gregory": ["Greg"], "david": ["Dave"], "jonathan": ["Jon"]}
# Words that say what a group is, not which: a site is not a group's own because both say the state's name.
COMMON = set(f"{G.NAMES['place'].lower()} action committee association political fund group company services health american america national state states public power inc corp corporation "
             "management partners holdings capital center commonwealth city county council business construction energy university united local party democratic republican "
             "future majority policy campaign leadership victory".split())
NOT_OWN = ("wikipedia.", "propublica.org", "ballotpedia.org", "influencewatch.org", "opensecrets.org", "linkedin.com", "facebook.com", "bbb.org", "buildzoom.com", "martindale.com",
           "avvo.com", "thebluebook.com", "mapquest.com", "npifinder.com", "naicslist.com", "bloomberg.com", "dnb.com", "actblue.com", "winred.com", ".gov")
TILE, PAD = 240, 16
TAKEN_OFF = G.CONFIG.get("pictures_taken_off", {})  # {donor: why}: the ones taken off after someone looked at every picture the rater chose


# ---- reading ----
robots, lock = {}, threading.Lock()


def load(url):
    """(status, final address, content type, body). Every hop is checked like the first."""
    try:
        for _ in range(5):
            if P.on(urlsplit(url).netloc, P.NEVER) or not P.public(url):
                return "not opened", url, "", b""
            no = P.refuses(P.robots_for(urlsplit(url).netloc, urlsplit(url).scheme, robots), url)
            if no:
                return f"refused: {no}", url, "", b""
            status, head, body = P.get(url)
            if status in (301, 302, 303, 307, 308) and head.get("Location"):
                url = urljoin(url, head["Location"])
                continue
            ok = status == 200 and len(body) <= P.MAX_BYTES
            return "ok" if ok else f"no page: {status}", url, (head.get("Content-Type") or "").lower(), body if ok else b""
        return "too many redirects", url, "", b""
    except Exception as e:  # one bad address must not stop the run; it is written down
        return f"failed: {type(e).__name__} {str(e)[:60]}", url, "", b""


def words(fragment):
    return no_contacts(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip())


def picture(body):
    """The bytes as an RGBA picture, or None. An SVG is drawn, never served: it can hold a script."""
    from PIL import Image
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    try:
        if b"<svg" in body[:4000].lower():
            body = subprocess.run(["rsvg-convert", "-w", "600", "--keep-aspect-ratio"], input=body, capture_output=True, timeout=20, check=True).stdout
        im = Image.open(io.BytesIO(body))
        if im.format == "ICO":
            im.size = max(im.info["sizes"])
        return im.convert("RGBA")
    except Exception:
        return None


# ---- people ----
def titles(name):
    """Wikipedia addresses the person could have. Which one is theirs is decided by what the page says."""
    p = SUFFIX.sub(" ", name).split()
    bare = [x for x in p if len(x.strip(".")) > 1]
    nick = re.findall(r'"([^"]+)"', name)
    forms = [f"{bare[0]} {bare[-1]}", *([f"{bare[0]} {bare[-2]} {bare[-1]}"] if len(bare) > 2 else []), *([f"{bare[1]} {bare[-1]}"] if len(bare) > 2 else []), *(f"{n} {bare[-1]}" for n in [*nick, *SHORT.get(bare[0].lower(), [])]), " ".join(p)]
    return [t.replace(" ", "_") for f in dict.fromkeys(forms) for t in (f, f"{f} (politician)", f"{f} ({G.NAMES['place']} politician)", *([f"{f} Jr."] if re.search(r"\bjr\b", name, re.I) else []))]


def free_picture(page, offices):
    """(picture address, file page) of the infobox when the page is about someone who held or ran for one of the offices here."""
    box = page.find('class="infobox')
    if box < 0:
        return None, "no infobox"
    lead = words(page[box:box + 60000]).lower()
    if not any(re.search(OFFICE[o], lead) for o in offices):
        return None, "another person, or the page does not name the office"
    cell = re.search(r'class="infobox-image.*?</td>', page[box:], re.S)
    file = cell and re.search(r'href="(?:https?://en\.wikipedia\.org)?/wiki/(File:[^"]+)"', cell.group(0))
    src = cell and re.search(r'<img[^>]*\ssrc="([^"]+)"', cell.group(0))
    if not file or not src or "/wikipedia/commons/" not in src.group(1):
        return None, "no free picture on the page"
    return (urljoin("https://en.wikipedia.org/", html.unescape(src.group(1))), "https://commons.wikimedia.org/wiki/" + file.group(1)), "ok"


def licence(page):
    """(short name, address, author) as the Commons page states them, or None if it is not a free licence."""
    page = page.replace("&#95;", "_")  # Commons writes the names of these fields so
    field = lambda c: (m := re.search(rf'class="{c}[^"]*"[^>]*>(.*?)</', page, re.S)) and words(m.group(1)) or ""
    short = field("licensetpl_short")
    author = re.search(r'id="fileinfotpl_aut".*?<td[^>]*>(.*?)</td>', page, re.S)
    return (short, field("licensetpl_link"), re.sub(r"^(.+) \1$", r"\1", words(author.group(1)))[:120] if author else "") if FREE.match(short) else None  # Commons writes "Unknown author" twice


def save(im, name):
    FILES.mkdir(parents=True, exist_ok=True)
    im.save(FILES / name, optimize=True)
    return name


def shrink(im, box):
    im = im.copy()
    im.thumbnail(box)
    return im


def faces():
    """[(id, name, the offices they ran for, the statewide office they hold now)] for everyone with a face and no photo from the legislature."""
    load_ = lambda f: json.loads((DATA / f).read_text())
    g, w, v = load_("v3-gifts.json"), load_("v3-flows.json"), load_("v2.json")
    office = lambda t: max((o for o in OFFICE if t.startswith(o)), key=len, default=None) or sys.exit(f"build.json, offices_in_words: say how Wikipedia writes the office of {t}")
    wide = {p[0]: (p[1], {office(r[0]) for r in p[4]}, next((r[0] for r in p[4] if r[2].startswith("won")), "")) for p in g["statewide"] if any(r[2].startswith("won") for r in p[4])}
    seated = {m["id"]: (m["name"], {MEMBER[m["body"]]}, "") for m in v["members"] if not m["photo"]}
    ran = {p[0]: (p[1], {office(r[0]) for r in p[4]}, "") for p in w["ran"]}
    return [(k, *x) for k, x in (ran | seated | wide).items()]


def portrait(office, name):
    """The state's own portrait of who holds a statewide office: the picture on the office's page described by their last name."""
    if not (home := OFFICIAL.get(office)):  # build.json, portraits: optional
        return None
    status, at, _, body = load(home)
    last = SUFFIX.sub(" ", name).split()[-1]
    for tag in re.findall(r"<img[^>]+>", body.decode("utf-8", "replace")):
        alt, src = (re.search(rf'\s{a}="([^"]*)"', tag) for a in ("alt", "src"))
        if alt and src and last in alt.group(1):
            url = urljoin(at, html.unescape(src.group(1)))
            im = picture(load(url)[3])
            return (im, url, home, "") if im else None
    return None


def person(row):
    k, name, offices, holds = row
    page_, url = OFFICIAL.get(k, ("", ""))
    blank = {"id": k, "name": name, "file": "", "status": "", "page": "", "page_says": "", "image_url": "", "credit": "", "licence": "", "licence_url": "", "source": "", "retrieved": TODAY, "your_judgment": ""}
    if page_:
        status, _, _, body = load(page_)
        shown = url.rsplit("/", 1)[1] in body.decode("utf-8", "replace")  # still the page's own picture: another holder would bring another
        if im := picture(load(url)[3]) if shown else None:
            return blank | {"file": save(shrink(im.convert("RGB"), (420, 560)), k + ".jpg"), "status": "ok", "page": page_, "page_says": "portrait on their official page", "image_url": url, "credit": G.NAMES["place"], "source": page_}
        return blank | {"status": f"the official page no longer shows the picture ({status})", "page": page_}
    if holds and (got := portrait(holds, name)):
        im, url, home, _ = got
        return blank | {"file": save(shrink(im.convert("RGB"), (420, 560)), k + ".jpg"), "status": "ok", "page": home, "page_says": f"portrait on the page of the {holds}", "image_url": url, "credit": f"Office of the {holds} of {G.NAMES['place']}", "source": home}
    why = "no Wikipedia page found"
    for t in titles(name):
        status, at, _, body = load("https://en.wikipedia.org/wiki/" + quote(t))
        if status != "ok":
            continue
        page = body.decode("utf-8", "replace")
        got, said = free_picture(page, offices)
        why = said if said != "no infobox" or why.startswith("no Wikipedia") else why
        if said == "no free picture on the page":
            return blank | {"status": said, "page": at}
        if not got:
            continue
        lic = licence(load(got[1])[3].decode("utf-8", "replace"))
        if not lic:
            return blank | {"status": "the picture has no free licence we could read", "page": at, "source": got[1]}
        im = picture(load(got[0])[3])
        first = next((x for x in map(words, re.findall(r"<p[ >].*?</p>", page, re.S)) if len(x) > 60), "")
        return blank | {"page": at, "page_says": first[:220], "image_url": got[0], "credit": lic[2], "licence": lic[0], "licence_url": lic[1], "source": got[1]} | (
            {"file": save(im.convert("RGB"), k + ".jpg"), "status": "ok"} if im else {"status": "the picture could not be opened"})
    return blank | {"status": why}


def people():
    have = [r for r in read(OUT / "people.csv") if r["status"] == "ok"] if (OUT / "people.csv").exists() else []
    rows = have
    for r in faces():
        if r[0] in {x["id"] for x in have}:
            continue
        rows = [*rows, person(r)]
        print(rows[-1]["status"], "|", r[1], "|", rows[-1]["page"], flush=True)
        write(OUT / "people.csv", list(rows[0]), rows)
    print(collections.Counter(r["status"] for r in rows))


# ---- logos ----
def own(name, url):
    """Whether a site's address carries the group's own name: a telling word of it, or its initials."""
    host = urlsplit(url).netloc.lower().removeprefix("www.")
    if not host or any(x in host for x in NOT_OWN):
        return False
    key = re.sub(r"[^a-z0-9]", "", ".".join(host.split(".")[:-1]))
    ws = re.findall(r"[a-z0-9]+", name.lower().replace("&", " and "))
    first = "".join(w[0] for w in ws if w not in ("inc", "llc", "pac", "the", "of", "and", "for"))
    return any(w in key for w in ws if len(w) > 3 and w not in COMMON) or len(key) > 2 and (first.startswith(key) or key.startswith(first) and len(first) > 2)


def sites():
    """{home page: [(funder id, name, what it is)]} from the pages that settled the industry labels."""
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    names = dict(con.execute("SELECT id, name FROM names WHERE kind = 'funder' AND valid_to IS NULL")) | {  # a donor another government labelled has its name only here
        r["funder_id"]: r["name"] for f in [*MONEY.glob("funders.csv"), *sorted(MONEY.glob("*/labels.csv"))] for r in read(f)}
    people_ = {r[0] for r in con.execute("SELECT id FROM funder WHERE kind = 'individual'")}  # a private person never gets a picture
    out = collections.defaultdict(list)
    for r in read(MONEY / "assignments.csv"):
        n = names.get(r["funder_id"], "")
        if r["funder_id"] not in people_ and "individual" not in r["behind"] and r["source"].startswith("http") and own(n, r["source"]):
            u = urlsplit(r["source"])
            out[f"{u.scheme}://{u.netloc}/"].append((r["funder_id"], n, r["behind"] or r["kind"]))
    return out


def named_logos(body, at):
    """[(how the page names it, address)] in the order tried: the square icon, the logo it declares, pictures it calls a logo."""
    from lxml import html as L
    doc = L.fromstring(body)
    size = lambda e: int((re.match(r"\d+", e.get("sizes") or "") or [0])[0])
    touch = sorted(doc.xpath('//link[contains(@rel, "apple-touch-icon")]'), key=size, reverse=True)[:1]
    declared = [m.replace("\\/", "/") for s in doc.xpath('//script[@type="application/ld+json"]/text()') for m in re.findall(r'"logo"\s*:\s*(?:\{[^{}]*?"url"\s*:\s*)?"([^"]+)"', s)][:1]
    called = [e for e in doc.iter("img") if "logo" in " ".join([*(e.get(a) or "" for a in ("src", "alt", "class", "id", "data-src")), *(p.get("class") or "" for p in list(e.iterancestors())[:3])]).lower()][:2]
    found = [("icon", e.get("href")) for e in touch] + [("declared", u) for u in declared] + [("picture", e.get("data-src") or e.get("src")) for e in called]
    links = [(how, urljoin(at, u.strip())) for how, u in found if u and not u.startswith("data:") and "{" not in u]
    text = lambda x: words((doc.xpath(x) or [""])[0])[:200]
    return list({u: (how, u) for how, u in reversed(links)}.values())[::-1], text("//title/text()"), text('//meta[@name="description"]/@content')


def tile(im):
    """The logo on a square of white, or of dark grey when the logo itself is nearly white."""
    from PIL import Image, ImageStat
    solid = im.getchannel("A").getextrema()[0] == 255  # before the edges are cut off
    box = im.getchannel("A").getbbox()
    im = im.crop(box) if box else im
    light = ImageStat.Stat(im.convert("L"), im.getchannel("A").point(lambda a: 255 if a > 40 else 0)).mean[0] if box else 255
    im = im.resize([max(1, round(x * (TILE - 2 * PAD) / max(im.size))) for x in im.size])
    out = Image.new("RGBA", (TILE, TILE), (255, 255, 255, 255) if solid or light < 200 else (38, 44, 54, 255))
    out.alpha_composite(im, ((TILE - im.width) // 2, (TILE - im.height) // 2))
    return out.convert("RGB")


def one_site(home):
    status, at, _, body = load(home)
    row, tiles = {"home": home, "final_url": at, "status": status, "title": "", "description": "", "retrieved": TODAY}, []
    if status != "ok":
        return row, []
    try:
        links, row["title"], row["description"] = named_logos(body, at)
    except Exception as e:
        return row | {"status": f"failed: {type(e).__name__}"}, []
    for how, u in links:
        im = picture(load(u)[3])
        if not im or max(im.size) < 48:
            continue
        t = tile(im)
        name = "logo-" + hashlib.sha1(t.tobytes()).hexdigest()[:12] + ".png"
        if name not in {x["file"] for x in tiles}:
            tiles.append({"home": home, "n": len(tiles) + 1, "how": how, "image_url": u, "width": im.width, "height": im.height, "file": save(t, name)})
    return row, tiles


def logos():
    homes = list(sites())
    done = {r["home"] for r in read(OUT / "sites.csv") if not r["status"].startswith("failed")} if (OUT / "sites.csv").exists() else set()
    rows = [r for r in read(OUT / "sites.csv") if r["home"] in done] if done else []
    tiles = [r for r in read(OUT / "candidates.csv")] if done else []
    with ThreadPoolExecutor(P.WORKERS) as ex:
        for row, found in ex.map(one_site, [h for h in homes if h not in done]):
            rows, tiles = [*rows, row], [*tiles, *found]
            print(row["status"], len(found), row["home"], flush=True)
            write(OUT / "sites.csv", list(row), rows)
            write(OUT / "candidates.csv", ["home", "n", "how", "image_url", "width", "height", "file"], tiles)
    print(len(rows), "sites;", len({t["home"] for t in tiles}), "with a picture;", collections.Counter(r["status"][:40] for r in rows).most_common(8))


def sheets():
    from PIL import Image, ImageDraw, ImageFont
    by, site, rows = collections.defaultdict(list), {r["home"]: r for r in read(OUT / "sites.csv")}, []
    for t in read(OUT / "candidates.csv"):
        by[t["home"]].append(t)
    SHEETS.mkdir(parents=True, exist_ok=True)
    judged = {r["id"] for f in OUT.glob("rate*/input.csv") if f.parent != RATE for r in read(f)}
    for home, groups in sites().items():
        groups = [x for x in groups if x[0] not in judged]
        if not by[home] or not groups:
            continue
        sheet = Image.new("RGB", ((TILE + 12) * len(by[home]) + 12, TILE + 60), (150, 160, 175))
        for i, t in enumerate(by[home]):
            x = 12 + i * (TILE + 12)
            ImageDraw.Draw(sheet).text((x + 4, 6), t["n"], fill="black", font=ImageFont.load_default(32))
            sheet.paste(Image.open(FILES / t["file"]), (x, 48))
        path = SHEETS / (hashlib.sha1(home.encode()).hexdigest()[:12] + ".png")
        sheet.save(path)
        rows += [{"id": k, "name": n, "what": what, "site": site[home]["final_url"], "site_title": site[home]["title"], "site_says": site[home]["description"], "sheet": str(path), "home": home} for k, n, what in groups]
    write(RATE / "input.csv", list(rows[0]), rows)
    of, method = (lambda p: str(p.relative_to(W))), OUT / "method"
    method.mkdir(exist_ok=True)
    if not (prompt := method / "rater_prompt.md").exists():
        prompt.write_text((W / "raters/prompts/logos.md").read_text(encoding="utf-8"), encoding="utf-8")
    if not (spec := method / f"spec{'_' + ROUND if ROUND else ''}.json").exists():
        spec.write_text(json.dumps({"name": f"logos-{G.ID}-{TODAY}", "date": TODAY, "input": of(RATE / "input.csv"), "id": "id", "show": ["name", "what", "site", "site_title", "site_says", "sheet"], "prompt": of(prompt),
            "raters": 1, "batches": max(1, -(-len(rows) // 12)), "fields": {"site_is": ["its own", "its parent's", "another's", "unclear"], "pick": ["0", "1", "2", "3", "4"]}, "agree_on": ["site_is", "pick"], "free": ["why"], "out": of(RATE), "tools": "Read,Write"}, indent=1))
    print(len(rows), "groups on", len({r["home"] for r in rows}), "sites; next: raters.py on", of(spec))


def apply():
    home = {r["id"]: r for f in sorted(OUT.glob("rate*/input.csv")) for r in read(f)}
    tiles = {(t["home"], t["n"]): t for t in read(OUT / "candidates.csv")}
    rows = []
    for r in (r for f in sorted(OUT.glob("rate*/agreed.csv")) for r in read(f)):
        i = home[r["id"]]
        t = tiles.get((i["home"], r["pick"])) if r["site_is"] in ("its own", "its parent's") else None
        rows.append({"id": r["id"], "name": i["name"], "file": t["file"] if t else "", "status": "ok" if t else "not used: " + ("no logo among the pictures" if r["site_is"] in ("its own", "its parent's") else "the site is not clearly the group's"),
                     "site_is": r["site_is"], "page": i["site"], "image_url": t["image_url"] if t else "", "why": r["r1_why"], "decided_by": "one rater; Claude looked at the picture", "your_judgment": ""})
        if r["id"] in TAKEN_OFF:
            rows[-1] |= {"file": "", "status": "not used: " + TAKEN_OFF[r["id"]], "decided_by": "Claude, against the rater"}
    write(OUT / "logos.csv", list(rows[0]), rows)
    print(collections.Counter(r["status"] for r in rows))


def check():
    OFFICE.update({"Delegate": r"virginia house of delegates", "Governor": r"governor of virginia"})
    COMMON.add("virginia")
    assert titles('Ghazala F. Hashmi')[0] == "Ghazala_Hashmi" and "Michelle_Lopes_Maldonado" in titles("Michelle Lopes Maldonado") and titles("Randolph Todd Critzer Jr")[0] == "Randolph_Critzer" and "Mark_Earley_Jr." in titles("Mark L. Earley Jr.")
    box = '<table class="infobox vcard"><td class="infobox-image"><a href="/wiki/File:A_B.jpg"><img alt="" src="//upload.wikimedia.org/wikipedia/commons/thumb/a/A_B.jpg/250px-A_B.jpg"/></a></td>Member of the <a>Virginia House of Delegates</a>'
    assert free_picture(box, {"Delegate"})[0] == ("https://upload.wikimedia.org/wikipedia/commons/thumb/a/A_B.jpg/250px-A_B.jpg", "https://commons.wikimedia.org/wiki/File:A_B.jpg")
    assert free_picture(box, {"Governor"})[0] is None and free_picture(box.replace("/commons/", "/en/"), {"Delegate"})[0] is None
    lic = '<span class="licensetpl&#95;link" style="display:none;">https://x/by-sa/4.0</span><span class="licensetpl_short" style="display:none;">{}</span><td id="fileinfotpl_aut">Author</td> <td><a>Jane Roe</a></td>'
    assert licence(lic.format("CC BY-SA 4.0")) == ("CC BY-SA 4.0", "https://x/by-sa/4.0", "Jane Roe") and licence(lic.format("Fair use")) is None and licence(lic.format("CC BY-NC 4.0")) is None
    assert own("Virginia Auto Dealers Association", "https://vada.com/x") and own("Clean Virginia Fund", "https://www.cleanvirginia.org/a")
    assert not own("Green Advocacy Project", "https://projects.propublica.org/x") and not own("Virginia Energy PAC", "https://virginiamercury.com/x")
    found, title, _ = named_logos(b'<title>A &amp; B</title><link rel="apple-touch-icon" href="/i.png"><img src="/hero.jpg"><div class="site-logo"><img src="l.svg"></div>', "https://a.org/")
    assert found == [("icon", "https://a.org/i.png"), ("picture", "https://a.org/l.svg")] and title == "A & B", found
    from PIL import Image
    assert tile(Image.new("RGBA", (300, 100), (255, 255, 255, 0))).size == (TILE, TILE) and picture(b"not a picture") is None
    white = Image.new("RGBA", (300, 100), (0, 0, 0, 0)); white.paste((255, 255, 255, 255), (50, 20, 200, 80))
    assert tile(white).getpixel((2, 2)) == (38, 44, 54), "a white logo needs a dark square"
    print("pictures self-check passes")


if __name__ == "__main__":
    G.run_step({"people": people, "logos": logos, "sheets": sheets, "apply": apply, "check": check})
