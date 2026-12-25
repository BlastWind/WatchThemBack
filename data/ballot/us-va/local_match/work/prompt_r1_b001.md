You match campaign groups to the local ballot questions they worked on. Use only the two files named here; no web, no memory of the events.

1. Read the groups: /Users/andrew.chen/repos/TrackVA/data/ballot/us-va/local_match/work/batch_001.jsonl (one JSON object a line: code, name, what the group worked on as found earlier, a quote, the first and last month it filed).
2. Read the questions: /Users/andrew.chen/repos/TrackVA/data/ballot/us-va/local_match/work/questions.txt (id | election date | place | title | text).

A group matches a question when the place is the same, the subject is the same, and the group was filing in the months before the vote or just after it.
A group that worked on several questions gets one row for each. When the place or the subject differs, or two questions fit and nothing tells which, do not guess: answer `none`.

Write /Users/andrew.chen/repos/TrackVA/data/ballot/us-va/local_match/rater_1/batch_001.csv as CSV with the header `code,question_id,reason`. Every group appears at least once. question_id is copied exactly from the questions file, or `none`. reason: under 15 words, in double quotes.
