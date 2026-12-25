"""Whether two records are one politician: the same rule for every government (data/people/METHOD.md).

A state gives a person a new id for each office, committee or chamber, so one politician arrives as several records. Two
records are proposed as one person only when the names fit AND something other than the name ties them:
  same      the names fit, nothing speaks against it, and there is a link: one campaign paid the other, both ran for the same
            seat, one committee is on both, or one left a chamber in the session in which the other joined the other chamber
  look up   the names fit but there is no link, or middle names or Jr/Sr disagree: a page must settle it, never the name
  different both voted in two chambers over the same days
  None      the names do not fit: never compared further
The rule only proposes. A pair is joined when the ledger says so (raters/ledger.py, entity person); joined ids are never
reused, so an old address or a comment made on an old id still finds the person."""
import itertools, re
from dataclasses import dataclass, field

TITLES = {"mr", "mrs", "ms", "miss", "dr", "hon", "honorable", "the", "del", "delegate", "sen", "senator", "rep", "rev", "lt", "gov", "governor",
          "councilman", "councilwoman", "mayor", "supervisor", "sheriff"}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}
NICKNAMES = [set(x.split()) for x in """abigail abby;alexander alex;andrew andy drew;angela angie;anthony tony;benjamin ben;charles charlie chuck;christopher chris;
cynthia cindy;daniel dan danny;david dave;deborah debbie deb;donald don;douglas doug;edward ed ted;elizabeth liz beth betsy;frederick fred;gerald jerry;gregory greg;
james jim jimmy;jeffrey jeff;jennifer jen jenny;john jack johnny;jonathan jon;joseph joe joey;joshua josh;katherine kate kathy katie;kathleen kathy kate;kenneth ken;kimberly kim;
lawrence larry;leonard len;margaret maggie peggy;martin marty;matthew matt;melissa missy;michael mike;nathaniel nate;nicholas nick;pamela pam;patricia pat patty;patrick pat;
peter pete;philip phillip phil;randolph randy;raymond ray;rebecca becky;richard rick dick;robert bob bobby rob;ronald ron;russell russ;samuel sam;sandra sandy;stephen steven steve;
susan sue;terence terrance terry;theodore ted;thomas tom tommy;timothy tim timmy;victoria vicky;vincent vince;walter walt;clifton cliff;jacqueline jackie;lillian lily;william bill billy will;zachary zach""".split(";")]


@dataclass
class Record:
    id: str
    name: str
    seats: set = field(default_factory=set)       # offices run for or held
    committees: set = field(default_factory=set)  # their own campaign committees
    voted: tuple = ()                             # (chamber, first day, last day) of recorded votes, days as YYYY-MM-DD
    moved: str = ""                               # 'left' or 'joined' a chamber during the session, else ''


def parts(name):
    """(last names, given names, suffix): 'Hon. Kevin S. Saucedo-Broach Jr' -> ('saucedo-broach', ['kevin', 's'], 'jr')."""
    words = [w for w in re.findall(r"[^\W\d_][\w'’\-]*", re.sub(r"\"[^\"]*\"|“[^”]*”|\([^)]*\)", " ", name.lower().replace(".", ""))) if w not in TITLES]
    suffix = next((w for w in words if w in SUFFIXES), "")
    words = [w for w in words if w not in SUFFIXES]
    return (words[-1], words[:-1], suffix) if words else ("", [], "")


def fits(a, b):
    """'yes', 'doubt' (middle names or Jr/Sr disagree) or '' (not the same name)."""
    (la, ga, sa), (lb, gb, sb) = parts(a), parts(b)
    if not ga or not gb or la.split("-")[-1] != lb.split("-")[-1]:
        return ""
    one = lambda x, y: x == y or min(len(x), len(y)) == 1 and x[0] == y[0]
    if not one(ga[0], gb[0]) and not any({ga[0], gb[0]} <= n for n in NICKNAMES):
        return ""
    ma, mb = ga[1:], gb[1:]
    return "doubt" if sa and sb and sa != sb or ma and mb and not any(one(x, y) for x in ma for y in mb) else "yes"


assert fits("Elizabeth B. Bennett-Parker", "Del. Elizabeth Bennett-Parker") == "yes" and fits("Mike J. Jones", "Michael J. Jones") == "yes"
assert fits("Kevin Salvador Saucedo Broach", "Kevin S. Saucedo-Broach") == "yes" and fits('Jonathan E. "Jed" Arnold', "Jonathan E.P. Arnold") == "yes"
assert fits("Michael Jones", "Michelle Morris Jones") == "" and fits("Mark Levine", "Mary Levine") == "" and fits("Garrett McGuire", "John J. McGuire III") == ""
assert fits("James Christopher Lewis", "Mr James Calvin Lewis Jr") == "doubt" and fits("John Smith Jr", "John Smith Sr") == "doubt"


def verdict(a, b, paid=lambda x, y: 0):
    """(verdict, [reasons]) for two Records, or None. paid(x, y): dollars between two committees, either way."""
    name = fits(a.name, b.name)
    if not name:
        return None
    if a.voted and b.voted and a.voted[0] != b.voted[0] and a.voted[1] <= b.voted[2] and b.voted[1] <= a.voted[2]:
        return "different", ["both voted, in two chambers, over the same days"]
    money = sum(paid(x, y) for x in a.committees for y in b.committees if x != y)
    links = [t for t, on in ((f"one campaign paid the other ${money:,.0f}", money > 0), ("the same campaign committee", a.committees & b.committees),
                             ("ran for the same seat: " + ", ".join(sorted(a.seats & b.seats)), a.seats & b.seats),
                             ("left one chamber and joined the other in one session", {a.moved, b.moved} == {"left", "joined"})) if on]
    return ("same", links) if links and name == "yes" else ("look up", links + (["middle names or Jr/Sr disagree"] if name == "doubt" else ["only the name"]))


_r = lambda i, name="Ann B. Lee", **k: Record(i, name, **k)
assert verdict(_r("1", seats={"h1"}), _r("2", seats={"h1", "s2"}))[0] == "same" and verdict(_r("1"), _r("2"))[0] == "look up" and verdict(_r("1"), _r("2", "Bo Lee")) is None
assert verdict(_r("1", committees={"x"}), _r("2", committees={"y"}), lambda x, y: 50) == ("same", ["one campaign paid the other $50"])
assert verdict(_r("1", voted=("H", "2026-01-20", "2026-02-09"), moved="left"), _r("2", voted=("S", "2026-02-19", "2026-03-09"), moved="joined"))[0] == "same"
assert verdict(_r("1", voted=("H", "2026-01-20", "2026-03-09")), _r("2", voted=("S", "2026-02-19", "2026-03-09"), seats={"s"}))[0] == "different"
assert verdict(_r("1", "Ann C. Lee", seats={"h1"}), _r("2", seats={"h1"}))[0] == "look up"  # a father and son, or a mistake: a page decides


def pairs(records, paid=lambda x, y: 0):
    return [(a, b, *v) for a, b in itertools.combinations(records, 2) if (v := verdict(a, b, paid))]


def groups(same):
    """The ids joined through each other, as sorted lists: [(1, 2), (2, 3)] -> [[1, 2, 3]]."""
    of = {}
    for a, b in same:
        g = of.get(a, {a}) | of.get(b, {b})
        of.update({i: g for i in g})
    return sorted({tuple(sorted(g)) for g in of.values()})


assert groups([(1, 2), (2, 3), (5, 4)]) == [(1, 2, 3), (4, 5)]
