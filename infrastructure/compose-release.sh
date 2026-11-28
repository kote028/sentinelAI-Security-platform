#!/usr/bin/env bash
# Run from a verified checkout on the authorized self-hosted release runner.
set -eu
: "${SENTINEL_ENV_FILE:?Set the path to the existing production environment file}"
test -r "$SENTINEL_ENV_FILE"
docker compose -p sentinelai --env-file "$SENTINEL_ENV_FILE" up --build -d --wait --wait-timeout 240
curl --fail --silent --show-error http://127.0.0.1:8080/api/health
