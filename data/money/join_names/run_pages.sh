#!/bin/sh
# searches (one at a time, taking turns with other runs), then up to four rounds of pages; run again after any stop
set -eu
cd "$(dirname "$0")/../../.."
HOUND="$(uv tool dir)/hound-mcp/bin/python" J=governments/us-va/normalize/join_names.py O=data/money/join_names
: "${SSL_CERT_FILE:=$(python3 -I -c 'import ssl; print(ssl.get_default_verify_paths().cafile or "")')}"
export SSL_CERT_FILE
"$HOUND" -I raters/search.py $O/work/queries.csv $O/searches.jsonl
for _ in 1 2 3 4; do
  python3 -I $J urls | tee $O/work/urls.log
  if grep -q "^0 not tried" $O/work/urls.log; then break; fi
  "$HOUND" -I raters/pages.py $O/work/urls.csv data/evidence/us-va/pages
done
echo "== PAGES DONE"
