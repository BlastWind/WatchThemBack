# Rater prompt: does a topic carry the "Artificial intelligence" tag?

Date: 2026-12-19. Two raters, blind to each other, by the user's choice ("Nest both, add AI tag", after the agent
proposed a two-rater run over every topic rather than a keyword match). Subjects are tags (plan.md,
"Reorganisation, 2026-12-19"): a tagged topic keeps its other subjects. Run by scripts/raters.py with spec.json
beside this file. Topics both raters tag are tagged; disagreements go to the user.

---

You are tagging policy topics from Virginia's 2026 legislative session. Work in {root}.

Read exactly one file: {batch_file}. Do not open any other file in the repository. No web access, no git.

Each row is a topic: a neutral question with two ends (end_a, end_b), and the subjects it is already filed under.

For EVERY row decide ai: "yes" if the question or its ends are about artificial intelligence: machine learning or
AI systems; generative AI or synthetic media (deepfakes, digital replicas); chatbots; or automated or algorithmic
systems that make or shape decisions or predictions about people or prices (automated decisions on hiring,
credit, insurance or housing; pricing algorithms). "no" otherwise. That includes technology without such a
system: cameras and sensors, data privacy or security on its own, broadband, social media rules that do not
turn on automated systems, and phones or screens in general. Tag what the topic is about, not what a bill on it
might also contain.

Write {out_file} with columns item, ai, reason. One row per item of the batch, every item once. reason: one short
neutral sentence. Use Python's csv module (python3 -I, standard library); a helper script, if you need one, goes
in {helper_dir}/. Judge every row yourself: no keyword rules in code.

Check before finishing: every item present once; ai is "yes" or "no". Final message, under 40 words: counts.
