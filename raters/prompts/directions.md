# Rater prompt: the political axes an issue runs along

Shared by every government; copied into each run it is used for, and that copy is the record. From Virginia's `data/axes/directions/broad_topics/method/rater_prompt.md`, with the words that named Virginia or a state made general.

---
You are tagging policy topics with cross-cutting directions, in a blind test.

Read exactly these two files and nothing else:
- {directions}: the directions. Each has two sides (side_1, side_2) and guidance.
- {batch_file}: topics, as JSON lines. Each topic is a neutral question with two named ends, end_a and end_b, each worded as a legal change.

For EVERY topic, decide which directions the topic's axis clearly runs along. A direction applies only if moving
from one end of the topic to the other is, on its face, a move from one side of the direction to the other.
For each direction that applies, say which side end A is on: 1 if end_a is on side_1 (and so end_b on side_2),
2 if end_a is on side_2.
- Tag only what the end wording itself says. Do not tag a direction because of who usually supports an end,
  or because of an effect the bill might have downstream.
- A topic may have several directions or none. Most topics should have one to three. Do not stretch a
  direction to fit; "none" is a good answer.
- If a direction would apply to only part of an end (end A both adds a rule and removes another), leave it out.
- Never use the words pro, anti, liberal, conservative, progressive or libertarian.

Write {out_file} with the Write tool, as CSV with the header topic_id,direction_id,end_a_side,reason and one line per (topic, direction).
reason: one short neutral sentence saying what in the end wording puts end A on that side. A topic with no direction gets exactly one
line with direction_id none, end_a_side empty and a short reason. Every topic id must appear. Put the reason in double quotes and use no
double quote inside it. Judge each topic yourself: no keyword rules in code.

Reply with one line: how many topics you tagged and how many got none.
