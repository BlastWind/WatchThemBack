"""Shared code names no government: python3 -I build/test_shared.py

What build/, raters/ and app/src/ are told about a government comes from governments/<id>/ (build.json, names.json, offices.json). A place's name or id
in the code itself means the next government would be shown Virginia's words. Comments, and the examples inside asserts and tests, may name one."""
import ast, json, re
from pathlib import Path

W = Path(__file__).resolve().parents[1]
places = [json.loads(p.read_text(encoding="utf-8"))["place"] for p in (W / "governments").glob("*/names.json")]
NAMED = re.compile(r"us-[a-z]{2}\b|" + "|".join(map(re.escape, places)), re.I)
# Allowed, each with why. Remove a line when its reason goes.
ALLOWED = {"app/src/v3home.ts": "the front page: who made the site, and the governments it is about",
           "raters/pages.py": "news sites the user ruled on by name",
           "raters/funder_second_pass.py": "takes the state's own words out of a name; not shared yet (AGENTS.md, \"Not shared yet\")"}


def python_words(text):
    """(line, words) of every string the program itself uses: no docstring, nothing inside an assert, a self-check (check) or under __main__."""
    def walk(node):
        if isinstance(node, ast.Assert) or getattr(node, "name", "") == "check" or isinstance(node, ast.If) and "__main__" in ast.dump(node.test):
            return
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            return
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, re.sub(r"--.*", "", node.value)  # and no comment inside its SQL
        for child in ast.iter_child_nodes(node):
            yield from walk(child)
    return walk(ast.parse(text))


def script_words(text):
    """(line, words) of a TypeScript file without its comments and console.asserts."""
    text = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m[0].count("\n"), text)
    return [(n, re.sub(r"(^|\s)//.*", "", line)) for n, line in enumerate(text.splitlines(), 1) if "console.assert" not in line]


assert [w for _, w in python_words('"""us-va"""\nx = "us-md"  # us-va\nassert x == "us-va"')] == ["us-md"]
assert [w for _, w in script_words("/* us-va\n */\nf('us-md'); // us-va")][2] == "f('us-md');"

if __name__ == "__main__":
    files = [p for folder, kind in (("build", "*.py"), ("raters", "*.py"), ("app/src", "*.ts")) for p in sorted((W / folder).glob(kind))
             if not p.name.startswith("test_") and not p.name.endswith(".test.ts") and p.name != "test.ts"]
    found = [f"{p.relative_to(W)}:{n}: {words.strip()[:120]}" for p in files if str(p.relative_to(W)) not in ALLOWED
             for n, words in (python_words if p.suffix == ".py" else script_words)(p.read_text(encoding="utf-8")) if NAMED.search(words)]
    assert not found, "shared code names a government; put it in that government's folder:\n" + "\n".join(found)
    print(f"no government is named in the {len(files)} shared files")
