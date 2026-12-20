# Records rater 1's hand-made picks for batch 02; decides nothing itself.
import csv, sys
batch, out = sys.argv[1], sys.argv[2]
P = """i0381|2|lowercase "of"
i0387|2|complete name, spelling 1 cut off
i0397|2|organisation; PAC share about 70%, not nearly all
i0405|2|no stray "?"
i0411|2|not all capitals
i0413|2|normal casing of "and"
i0425|2|organisation; PAC share about 70%
i0426|3|Virginia spelled out, no account suffix
i0428|3|complete "Trust"
i0431|3|fuller, initial punctuated
i0440|2|organisation; PAC share about two thirds
i0445|2|fuller, normal casing
i0446|2|no parenthetical acronym
i0448|3|Company spelled out, no typo
i0451|5|organisation full name; PAC share about 73%
i0453|3|organisation; PAC share about 79%
i0454|2|organisation; PAC share about 56%
i0455|2|lowercase "a"
i0461|2|fuller name
i0466|2|apostrophe correct
i0476|2|organisation; PAC share about 71%
i0482|2|dollar tie, fuller
i0483|2|organisation; PAC share about 73%
i0486|2|lowercase "for", dollar tie
i0497|2|organisation; PAC spellings under half
i0506|2|lowercase "for"
i0515|2|hyphen and Company spelled out
i0516|2|Association spelled out
i0517|2|organisation; COPE fund share about two thirds
i0521|2|no stray code prefix
i0535|2|organisation; PAC share about 76%
i0537|2|organisation; PAC share about 63%
i0547|2|organisation; PAC share about 75%
i0550|2|complete name with Company
i0554|2|dollar tie, fuller
i0558|3|plural as in most spellings, with LLC
i0561|3|hyphenated spelling is correct
i0566|2|normal casing offered
i0573|2|dollar tie, fuller
i0575|2|organisation; PAC share about 70%
i0576|2|Production spelled out
i0580|2|organisation; PAC share 60%
i0583|2|dollar tie, fuller, more gifts
i0585|2|no dangling FBO
i0586|2|dollar tie, full stop after Inc
i0604|2|Association spelled out, lowercase "of"
i0606|2|lowercase "for"
i0608|3|organisation; PAC share about 63%
i0612|2|organisation; PAC share about 70%
i0615|2|organisation; PAC share about 72%
i0625|2|dollar tie, fuller
i0628|2|normal casing offered
i0629|2|Virginia spelled out
i0631|3|organisation, AIA spelled out; PAC under half
i0633|4|clean PAC name, no parenthetical
i0637|3|organisation; PAC share about 78%
i0638|2|dollar tie, fuller
i0644|2|organisation, Virginia spelled out; PAC under half
i0646|2|NoVA casing used in most spellings
i0647|2|dollar tie, fuller
i0655|3|organisation spelled out; PAC share about 84%
i0664|2|organisation; PAC share about 76%
i0670|2|initial punctuated
i0676|2|organisation; PAC share about 62%
i0679|2|dollar tie, hyphenated, more gifts
i0680|2|Inc not INC
i0681|2|dollar tie, fuller
i0685|8|Virginia spelled out, with LLC
i0697|2|lowercase "for"
i0700|2|dollar tie, full stop after Inc
i0702|2|dollar tie, fuller
i0705|2|capitalised, words spelled out
i0710|2|correct spelling
i0713|2|lowercase "for", plain apostrophe
i0716|2|dollar tie, fuller
i0717|2|no "Operating Account"
i0721|2|Company spelled out, no "CO."
i0722|2|lowercase "for"
i0723|2|dollar tie, fuller"""
picks = {i: (int(n), r) for i, n, r in (l.split("|") for l in P.splitlines())}
rows = list(csv.DictReader(open(batch, newline="", encoding="utf-8")))
ids = [r["item"] for r in rows]
assert len(ids) == len(set(ids)) == 366 and set(picks) <= set(ids)
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["item", "pick", "reason"])
    for r in rows:
        n, why = picks.get(r["item"], (1, "clean spelling, most dollars"))
        assert r[f"name_{n}"].strip(), r["item"]
        w.writerow([r["item"], n, why])
print(len(rows), sum(1 for i in ids if i not in picks))
