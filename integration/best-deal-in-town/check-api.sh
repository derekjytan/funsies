#!/usr/bin/env bash
set +x
set -euo pipefail

if [ -z "${BEST_DEAL_TOKEN:-}" ]; then
  printf 'Set BEST_DEAL_TOKEN using the token from your interviewer.\n' >&2
  exit 1
fi
case "$BEST_DEAL_TOKEN" in
  *[!A-Za-z0-9._-]*) printf 'Copy the exercise token exactly, without spaces or quotes.\n' >&2; exit 1 ;;
esac
if ! command -v curl >/dev/null; then
  printf 'curl is unavailable. Ask your interviewer for setup help or use your HTTP client.\n' >&2
  exit 1
fi

# Pass the credential through stdin so it does not appear in process arguments.
if BEST_DEAL_HTTP_STATUS=$(
  printf 'header = "Authorization: Bearer %s"\n' "$BEST_DEAL_TOKEN" |
    curl --disable --silent --show-error --config - \
      --connect-timeout 10 --max-time 15 --output /dev/null \
      --write-out '%{http_code}' \
      'https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/cards/TRG1_01_NF'
); then
  case "$BEST_DEAL_HTTP_STATUS" in
    200) printf 'API access is ready (HTTP 200).\n'; exit 0 ;;
    401) printf 'API authentication failed (HTTP 401). Check the token and expiry with your interviewer.\n' >&2 ;;
    429) printf 'API rate limit reached (HTTP 429). Wait at least one second before trying again.\n' >&2 ;;
    502|503) printf 'API temporarily unavailable (HTTP %s). Tell your interviewer before retrying.\n' "$BEST_DEAL_HTTP_STATUS" >&2 ;;
    *) printf 'API check failed (HTTP %s). Tell your interviewer.\n' "$BEST_DEAL_HTTP_STATUS" >&2 ;;
  esac
else
  BEST_DEAL_CURL_EXIT=$?
  case "$BEST_DEAL_CURL_EXIT" in
    60) printf 'TLS certificate verification failed. Check your trusted CA setup; keep verification enabled.\n' >&2 ;;
    28) printf 'API connection timed out. Check your network connection with your interviewer.\n' >&2 ;;
    *) printf 'API connection failed (curl exit %s). Check network/TLS setup with your interviewer.\n' "$BEST_DEAL_CURL_EXIT" >&2 ;;
  esac
fi
exit 1
