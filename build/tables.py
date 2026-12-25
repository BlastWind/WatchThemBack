"""The standard tables: what every government's sources are turned into, and all that the shared build reads. Written down once, here.

A government's normalize/ scripts fill VOTES, OFFICES and LAW (only the tables it has a source for; an empty table is an empty view, never an
error), and its load_money.py hands filings to build_money.py, which fills MONEY. RULINGS is filled by build_issues.py from the raters' files
and the ledger, NETWORK by build_network.py. Ids: goal/README.md. A day (date_raw) is kept as the source writes it, M/D/YYYY or YYYY-MM-DD."""
import re


def fresh(con, schema):
    """Drop one group of tables and create it empty, so a step can be run again on its own."""
    con.executescript("".join(f"DROP TABLE IF EXISTS {t};" for t in re.findall(r"CREATE TABLE (\w+)", schema)) + schema)


def holds(con, table):
    """Whether this government's loader gave the table any row. An empty one means nobody has looked, not that there is nothing."""
    return con.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() is not None


def fill_in(con):
    """Create the groups no step has made yet, empty, so every shared step can read every table whatever a government has."""
    for schema in (RULINGS, MONEY, OFFICES, LAW, NEWS, NETWORK):
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name = ?", re.findall(r"CREATE TABLE (\w+)", schema)[:1]).fetchone():
            con.executescript(schema)


VOTES = """
-- One row for each sitting of the legislature or council. held: 1 when its own files are loaded, 0 when only bills carried over from it are.
CREATE TABLE session (id TEXT PRIMARY KEY, name TEXT, starts TEXT, held INTEGER);
CREATE TABLE names (id TEXT, kind TEXT, name TEXT, valid_from TEXT, valid_to TEXT, jurisdiction TEXT, source TEXT);
CREATE INDEX names_id ON names (id);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE member (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, source_id TEXT UNIQUE, name_raw TEXT,
                     party TEXT, district TEXT, party_source_raw TEXT, seat_source TEXT);
-- key: the bill in an address and a file name ('HB19' in the latest regular session, '2025-HB19' in any other). session: the session it was
-- introduced in. kind: 'bill' or 'resolution'; resolutions that only honour someone are not loaded.
CREATE TABLE bill (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, session TEXT, number TEXT, title_raw TEXT,
                   lis_url TEXT, key TEXT UNIQUE, kind TEXT, label TEXT, last_session TEXT, introduced TEXT, summary TEXT, summary_kind TEXT,
                   chief_id TEXT, chief_name TEXT);
-- label: how pages name it ('HB 19 (2025)'). last_session: the newest session whose files hold it. introduced: a day as the source writes it.
-- summary: plain text. chief_id: the member who brought it, NULL when they are no member we know; chief_name is always shown.
-- One name a ruling or a file may use for a bill, and the bill it means: a carried-over bill is named by either session.
CREATE TABLE bill_alias (session TEXT, number TEXT, bill_id TEXT, PRIMARY KEY (session, number));
-- Every line of a bill's history, in order. letter: the body it happened in (names.json, bodies), 'G' for the executive, or ''. roll_call_id: the
-- vote the line reports, whether we hold it or not; ''.
CREATE TABLE bill_history (bill_id TEXT, date_raw TEXT, letter TEXT, line TEXT, roll_call_id TEXT);
-- Resolutions that only honour someone: listed and counted, never placed, and their votes count toward nothing.
CREATE TABLE honor (id TEXT PRIMARY KEY, session TEXT, label TEXT, title TEXT, introduced TEXT, outcome TEXT, chief_name TEXT, url TEXT);
-- Everyone who put their name to a bill: role is 'chief patron', 'chief co-patron' or 'co-patron'.
CREATE TABLE bill_patron (bill_id TEXT, member_id TEXT, role TEXT, PRIMARY KEY (bill_id, member_id, role));
CREATE TABLE roll_call (id TEXT, bill_id TEXT, jurisdiction TEXT, body TEXT, stage TEXT, history_raw TEXT,
                        date_raw TEXT, yeas INTEGER, nays INTEGER, printed_yeas INTEGER, printed_nays INTEGER,
                        lis_url TEXT, committee TEXT, motion TEXT, motion_raw TEXT, division TEXT, line TEXT, chair TEXT,
                        PRIMARY KEY (id, bill_id));
-- line: the history line without its letter. chair: 'yes' or 'no' when the line says how the chair broke a tie, else ''.

-- stage: 'final passage', 'floor' (any other vote of a chamber on the bill), 'committee' or 'subcommittee'. committee and motion
-- (report, kill, other) are filled for the last two only; motion_raw, what was voted on, for all but final passage. division: near-unanimous, party-line, cross-party or '' (build/build_issues.py, which fills it).
-- How each bill ended: outcome is one of OUTCOMES or '' (not found by us); chamber and place say where, if the
-- line names it; outcome_raw is the history line that decided it.
CREATE TABLE outcome (bill_id TEXT PRIMARY KEY, jurisdiction TEXT, outcome TEXT, chamber TEXT, place TEXT,
                      date_raw TEXT, outcome_raw TEXT);
-- Committee (a hidden noun): standing committees and their subcommittees (parent_id), who sits on each, and the
-- bills referred to each committee. Virginia gives no roles (chair) and no dates for seats: not found by us.
CREATE TABLE committee (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, parent_id TEXT, code TEXT, name TEXT, source TEXT);
CREATE TABLE committee_seat (committee_id TEXT, member_id TEXT, session TEXT, source TEXT, PRIMARY KEY (committee_id, member_id, session));
-- One row per referral line in the bill's history ("Referred to Committee on Finance", "Rereferred from A to B").
CREATE INDEX seats_by_session ON committee_seat (session);
CREATE TABLE bill_committee (bill_id TEXT, committee_id TEXT, date_raw TEXT, history_raw TEXT);
CREATE TABLE member_vote (roll_call_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT, vote TEXT,
                          PRIMARY KEY (roll_call_id, member_id));
"""

RULINGS = """
-- shortcut: subjects are the top level of the topic tree, kept as a flat table, fold into one tree when a
-- second level is needed.
CREATE TABLE subject (id TEXT PRIMARY KEY, name TEXT);
CREATE TABLE topic (id TEXT PRIMARY KEY, jurisdiction TEXT, body TEXT, question TEXT, end_a TEXT, end_b TEXT,
                    status TEXT);
-- Subjects are tags, not homes (the user, 2026-12-19): a topic carries every subject it was drafted under,
-- including the subjects of topics folded into it. basis: 'drafted under' or 'from <folded topic id>'.
CREATE TABLE topic_subject (topic_id TEXT, subject_id TEXT, basis TEXT, PRIMARY KEY (topic_id, subject_id));
-- The topic tree (ledger rulings "narrower"): child_id is a narrower case of parent_id. ends 'flipped' means the
-- child's end A is toward the parent's end B. A bill on a child counts toward its parents too.
CREATE TABLE topic_parent (child_id TEXT PRIMARY KEY, parent_id TEXT, ends TEXT, basis TEXT);
-- centrality: 'main' if the topic is what the bill is mainly about, 'secondary' for a side provision (shown,
-- never counted in a member's score).
CREATE TABLE assignment (bill_id TEXT, topic_id TEXT, jurisdiction TEXT, body TEXT, end TEXT, reason TEXT,
                         basis TEXT, centrality TEXT);
-- Routine business: a bill two raters agreed has no two ends. A label, never a topic. kind is '' when they did not agree on it.
CREATE TABLE bill_routine (bill_id TEXT PRIMARY KEY, kind TEXT, basis TEXT);
-- The subjects of a bill on no topic, routine or not placed yet. A bill on a topic has its topics' subjects.
CREATE TABLE bill_subject (bill_id TEXT, subject_id TEXT, basis TEXT, PRIMARY KEY (bill_id, subject_id));
-- A topic folded into another because both asked one question (ledger rulings "same"). Its bills now sit on
-- into_id; ends 'flipped' means its end A was the kept topic's end B, so its bills' ends were swapped.
CREATE TABLE topic_merge (from_id TEXT PRIMARY KEY, into_id TEXT, ends TEXT, from_question TEXT, basis TEXT);
-- Directions that cut across subjects (data/axes/directions/). Only directions whose name and two sides the user
-- approved for publishing are loaded; wording_basis says who approved them and when.
-- vote_test: one plain sentence from scripts/directions_v2.py test, run on the previous build's votes ('' if not run).
CREATE TABLE direction (id TEXT PRIMARY KEY, name TEXT, side_1 TEXT, side_2 TEXT, guidance TEXT, wording_basis TEXT,
                        vote_test TEXT);
-- end_a_side: 1 if the topic's end A is on the direction's side 1 (and end B on side 2), 2 the other way round.
CREATE TABLE topic_direction (topic_id TEXT, direction_id TEXT, end_a_side INTEGER, reason TEXT, basis TEXT,
                              PRIMARY KEY (topic_id, direction_id));
"""

MONEY = """
CREATE TABLE funder (id TEXT PRIMARY KEY, kind TEXT, detail TEXT, kind_basis TEXT, status TEXT);
-- Industry (a hidden noun): the shared list (data/registry/industries.json) and the published tags
-- (data/money/industry/assignments.csv: two raters agreeing, with their evidence; memory-only tags are held).
CREATE TABLE industry (id TEXT PRIMARY KEY, name TEXT, description TEXT, not_included TEXT, decided_by TEXT, source TEXT);
CREATE TABLE funder_industry (funder_id TEXT PRIMARY KEY, industry_id TEXT, kind TEXT, behind TEXT, decided_by TEXT, basis TEXT, source TEXT);
-- A funder id merged into another by the user's "same funder" ruling: the old id points to the one kept.
-- from_name/kind/detail/total: what the merged id was on its own, so a parent organisation's page can list the
-- names folded into it (its PAC, other spellings) with their own kind and dollars (user, 2026-12-19).
CREATE TABLE funder_merge (from_id TEXT PRIMARY KEY, into_id TEXT, ruling TEXT, from_name TEXT, from_kind TEXT,
                           from_detail TEXT, from_total REAL);
CREATE TABLE campaign_committee (id TEXT PRIMARY KEY, member_id TEXT, jurisdiction TEXT, code TEXT, name_raw TEXT,
                                 evidence TEXT, status TEXT);
CREATE TABLE contribution (funder_id TEXT, committee_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT,
                           date TEXT, amount REAL, report_id TEXT, raw_donor_name TEXT, source TEXT, donor_id TEXT, politician_id TEXT);
-- politician_id: whose committee received it (a member's id for a member, blank member_id otherwise).
-- committee_politician: every candidate committee whose money is loaded, and the politician it belongs to.
CREATE TABLE committee_politician (code TEXT PRIMARY KEY, politician_id TEXT, member_id TEXT, name TEXT, office TEXT);
-- donor_id: the donor's id before any ruling merged it (funder_id is after); blank in the small-gift aggregate.
-- Spending: Schedule D payments by the member's candidate committees (latest version of each report). payee_committee
-- is the committee type when the payee's name is a registered committee's name, else ''. purpose_raw is the
-- committee's own words. category is the spending category of that purpose (data/money/spending/assignments.csv,
-- matched case- and space-insensitively); '' when the purpose has not been sorted yet.
CREATE TABLE payment (committee_id TEXT, member_id TEXT, jurisdiction TEXT, body TEXT, date TEXT, amount REAL,
                      payee_raw TEXT, payee_is_individual INTEGER, payee_committee TEXT, purpose_raw TEXT,
                      report_id TEXT, source TEXT, politician_id TEXT, category TEXT);
CREATE INDEX payment_member ON payment (member_id);
CREATE INDEX payment_politician ON payment (politician_id);
CREATE INDEX contribution_member ON contribution (member_id);
CREATE INDEX contribution_funder ON contribution (funder_id);
CREATE INDEX contribution_politician ON contribution (politician_id);
"""

OFFICES = """
CREATE TABLE office (id TEXT PRIMARY KEY, jurisdiction TEXT, name TEXT, body TEXT, district TEXT, source TEXT);
CREATE TABLE election (id TEXT PRIMARY KEY, office_id TEXT, cycle TEXT, kind TEXT);
CREATE TABLE politician (id TEXT PRIMARY KEY, jurisdiction TEXT, name TEXT, member_id TEXT, basis TEXT);
CREATE TABLE candidacy (politician_id TEXT, election_id TEXT, committee_code TEXT, committee_name TEXT, party TEXT,
                        name_raw TEXT, result TEXT, source TEXT, votes INTEGER, result_source TEXT, PRIMARY KEY (politician_id, election_id, committee_code));
-- What the executive did with a bill; politician_id is whoever held the office that day.
CREATE TABLE governor_action (bill_id TEXT, date TEXT, action TEXT, chapter TEXT, line TEXT, politician_id TEXT);
CREATE TABLE result (contest TEXT, date TEXT, stage TEXT, primary_party TEXT, office_id TEXT, candidate TEXT, party TEXT,
                     votes INTEGER, contest_votes INTEGER, winner INTEGER, official INTEGER, source TEXT, winner_basis TEXT);
-- Who held an office the whole place elects, from which day (the government's terms.csv), in the file's order.
CREATE TABLE office_term (office TEXT, since TEXT, politician_id TEXT, name TEXT);
"""

LAW = """
CREATE TABLE law (id TEXT PRIMARY KEY, jurisdiction TEXT, section TEXT, heading TEXT, title_num TEXT, title_name TEXT,
                  chapter_num TEXT, chapter_name TEXT, url TEXT, source TEXT);
CREATE TABLE law_change (law_id TEXT, year TEXT, acts_chapter INTEGER, bill_number TEXT, bill_id TEXT, source TEXT);
CREATE TABLE bill_law (bill_id TEXT, law_id TEXT, basis TEXT);
"""

NEWS = """
CREATE TABLE news_article (id TEXT PRIMARY KEY, outlet TEXT, date TEXT, url TEXT, headline TEXT);
CREATE TABLE news_mention (article_id TEXT, entity_kind TEXT, entity_id TEXT, about TEXT, bill TEXT, quote TEXT, decided_by TEXT);
"""

NETWORK = """
-- network_node: every committee that filed (kind committee, code set) and every donor to one. id: '<prefix>-cf-<code>' for a
-- registered committee, else the funder id. funder_id: the funder this node is, or is part of, on the funder pages.
CREATE TABLE network_node (id TEXT PRIMARY KEY, name TEXT, kind TEXT, ctype TEXT, code TEXT, funder_id TEXT,
                           politician_id TEXT, member_id TEXT, total_in REAL, total_out REAL, reported_out REAL);
-- network_flow: one donor's itemised cash gifts (Schedule A) to one committee. report_ids: every report they are in.
-- from_id 'funder-individuals-small': individuals whose gifts across the network are under $1,000, never named.
CREATE TABLE network_flow_month (from_id TEXT, to_id TEXT, month TEXT, total REAL); -- the same gifts, by the month (YYYY-MM) each was given
CREATE TABLE network_flow (from_id TEXT, to_id TEXT, total REAL, gifts INTEGER, first_date TEXT, last_date TEXT,
                           report_ids TEXT, basis TEXT, PRIMARY KEY (from_id, to_id));
"""
