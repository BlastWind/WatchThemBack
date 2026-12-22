#!/bin/sh
# The whole evidence run for one spec, in order; every step skips what is done, so run it again after any stop.
#   sh raters/run_evidence.sh <spec.json> [parallel rating runs, default 4] [ids "a,b"]
# Searches and pages go one at a time: never start two of these at once. Exit code 2: the search engines are refusing
# us; wait an hour and run the same command. Nothing here publishes: raters/verify.py does, afterwards.
set -eu
cd "$(dirname "$0")/.."
SPEC=$1 PAR=${2:-4} IDS=${3:-}
HOUND="$(uv tool dir)/hound-mcp/bin/python"
get() { python3 -I -c "import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], ''))" "$SPEC" "$1"; }
OUT=$(get out) SEARCHES=$(get searches) PAGES=$(get pages)
: "${SSL_CERT_FILE:=$(python3 -I -c 'import ssl; print(ssl.get_default_verify_paths().cafile or "")')}"
export SSL_CERT_FILE  # the certificates this computer trusts; Hound's Python does not know them by itself

rate() { python3 -I raters/evidence.py "$1" "$SPEC" "$IDS" && python3 -I raters/run_claude.py "$OUT/$1/spec.json" "$PAR" haiku; }
gather() {
  python3 -I raters/evidence.py queries "$SPEC" "$IDS"
  "$HOUND" -I raters/search.py "$OUT/work/queries.csv" "$SEARCHES"
  for _ in 1 2 3 4; do  # each round opens the next result in place of a page that refused us
    python3 -I raters/evidence.py urls "$SPEC" "$IDS" | tee "$OUT/work/urls.log"
    if grep -q " 0 not tried" "$OUT/work/urls.log"; then break; fi
    "$HOUND" -I raters/pages.py "$OUT/work/urls.csv" "$PAGES"
  done
}

[ -z "$(get starts)" ] || rate ask
gather
rate write
gather
rate finish
rate check
python3 -I raters/evidence.py report "$SPEC" "$IDS"
