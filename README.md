> **TODO:** set up proper databases once the prototype has settled. Today the site reads pre-built JSON files and one SQLite file for each government (`app/us-va.db`).

# WatchThemBack

See how your politicians vote, who funds them, and how the two line up. Everything shown comes from public records. Virginia's state government is built; the method is meant for any government.

- `AGENTS.md`: the whole procedure for working here and for adding a government, for people and AI agents. `playbook/example/` is a tested template.
- `plan.md`: the design, the rules and the decisions so far.
- `FINDINGS.md`: what Virginia's public data can and cannot support.
- `app/README.md`: how to build the data, run the site locally and deploy it.

Web search for AI agents runs on Hound, pinned in `.mcp.json`. It needs [uv](https://docs.astral.sh/uv/); before the first session run `uvx --python 3.12 --exclude-newer 2026-07-25 --from 'hound-mcp[all]==12.4.1' hound -v` once, because the first download can outlast Claude Code's connection timeout. Claude Code asks once whether to trust the server.
