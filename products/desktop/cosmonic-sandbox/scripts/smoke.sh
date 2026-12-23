#!/usr/bin/env bash
# A short smoke test for a deployed Cosmonic Desktop workload that uses few tokens.
# Usage: H=http://<name>.localhost:8200 ./smoke.sh
#    or:  H=http://127.0.0.1:8200 HOST=<name>.localhost ./smoke.sh   (no DNS needed)
# Add per-app assertions in the marked section. Exits non-zero if any check fails.
set -euo pipefail
H="${H:?set H to the app base URL, e.g. http://my-app.localhost:8200}"
HDR=(); [[ -n "${HOST:-}" ]] && HDR=(-H "Host: $HOST")
pass=0; fail=0

check() { # check "<desc>" "<expected-substr>" <curl-args...>
  local desc="$1" want="$2"; shift 2
  local got; got="$(curl -s ${HDR[@]+"${HDR[@]}"} "$@" || true)"
  if [[ "$got" == *"$want"* ]]; then echo "ok   $desc"; ((++pass))
  else echo "FAIL $desc (wanted '$want')"; ((++fail)); fi
}

code() { # code "<desc>" <expected> "<url>"
  local desc="$1" want="$2" url="$3"
  local got; got="$(curl -s ${HDR[@]+"${HDR[@]}"} -o /dev/null -w '%{http_code}' "$url" || true)"
  if [[ "$got" == "$want" ]]; then echo "ok   $desc ($got)"; ((++pass))
  else echo "FAIL $desc (got $got want $want)"; ((++fail)); fi
}

code "home 200"        200 "$H/"
code "unknown 404"     404 "$H/nope"
# ---- add per-app assertions here, e.g.: ----
# check "echo returns msg" '"message":"hi"' "$H/api/echo?msg=hi"

echo "---- $pass passed, $fail failed ----"
[[ "$fail" -eq 0 ]]
