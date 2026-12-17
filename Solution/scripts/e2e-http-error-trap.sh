# Observability only: retain the original exit status and never print commands.
set -E
trap 'e2e_error_code=$?; printf "E2E_HTTP_ERROR_V1|%s|%s|%s|%s\n" "${JORNADA_E2E_PHASE:-unknown}" "${BASH_SOURCE[0]##*/}" "$LINENO" "$e2e_error_code" >&2' ERR
