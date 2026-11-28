#!/usr/bin/env bash
# Create a throwaway Unix-socket-only cluster owned by the invoking user.
set -eu
temp=$(mktemp -d)
chmod 700 "$temp"
cleanup() {
  if test -f "$temp/data/postmaster.pid"; then pg_ctl -D "$temp/data" -m fast -w stop >/dev/null; fi
  python3 -c 'import shutil,sys;shutil.rmtree(sys.argv[1])' "$temp"
}
trap cleanup EXIT
initdb -D "$temp/data" --auth-local=trust --auth-host=reject --no-locale -E UTF8 >/dev/null
pg_ctl -D "$temp/data" -l "$temp/server.log" -o "-k $temp -c listen_addresses='' -p 55439" -w start >/dev/null
createdb -h "$temp" -p 55439 sentinel_test
export DATABASE_URL="postgresql+psycopg:///sentinel_test?host=$temp&port=55439"
.venv/bin/alembic upgrade head
.venv/bin/alembic check
SENTINEL_TEST_DATABASE="$DATABASE_URL" .venv/bin/python -m pytest -q backend/tests
