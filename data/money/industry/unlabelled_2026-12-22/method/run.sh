#!/bin/sh
# Searches one at a time, pages at one request a second per site, then two blind Haiku raters, 8 sessions at a time.
set -eu
cd "$(dirname "$0")/../../../../.."
D=data/money/industry/unlabelled_2026-12-22 HOUND="$(uv tool dir)/hound-mcp/bin/python" F=governments/us-va/normalize/face_labels.py
: "${SSL_CERT_FILE:=$(python3 -I -c 'import ssl; print(ssl.get_default_verify_paths().cafile or "")')}"; export SSL_CERT_FILE
"$HOUND" -I raters/search.py $D/work/queries.csv $D/searches.jsonl
for _ in 1 2 3 4; do
  python3 -I $F urls unlabelled | tee $D/work/urls.log
  if grep -q "^0 not tried" $D/work/urls.log; then break; fi
  "$HOUND" -I raters/pages.py $D/work/urls.csv data/evidence/us-va/pages
done
[ -f $D/rate/work/key.csv ] || { python3 -I $F evidence unlabelled; python3 -I raters/raters.py prep $D/method/spec.json .; }
python3 -I raters/run_claude.py $D/method/spec.json 8 haiku
python3 -I raters/raters.py final $D/method/spec.json .
