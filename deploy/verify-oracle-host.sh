#!/usr/bin/env bash
set -euo pipefail

WEBROOT="${WEBROOT:-/var/www/creator-agent-office}"
DOMAIN="${1:-}"
FAILED=0

pass() { printf 'PASS  %s\n' "$1"; }
fail() { printf 'FAIL  %s\n' "$1" >&2; FAILED=1; }

if [[ ! -d "$WEBROOT" ]]; then
  fail "web root exists: $WEBROOT"
  exit 1
fi

expected="$(mktemp)"
actual="$(mktemp)"
trap 'rm -f "$expected" "$actual"' EXIT

printf '%s\n'   _headers   dashboard.html   index.html   assets/agent-orchestra-v3.png   assets/app.css   assets/app.js | sort > "$expected"
find "$WEBROOT" -type f -printf '%P\n' | sort > "$actual"

if diff -u "$expected" "$actual" >/dev/null; then
  pass "public artifact allowlist"
else
  diff -u "$expected" "$actual" || true
  fail "unexpected public file"
fi

if find "$WEBROOT" -type l -print -quit | grep -q .; then
  fail "no symlink in web root"
else
  pass "no symlink in web root"
fi

if find "$WEBROOT" -type f -perm /022 -print -quit | grep -q .; then
  fail "public files are not group/world writable"
else
  pass "public file permissions"
fi

if grep -RIlE 'BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|gh[pousr]_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}' "$WEBROOT" >/dev/null; then
  fail "no secret pattern in web root"
else
  pass "secret pattern scan"
fi

if grep -EI '"(shooting_address|sender_shooting_address|sha256|source_url)"[[:space:]]*:' "$WEBROOT"/index.html >/dev/null; then
  fail "no private planning fields in public HTML"
else
  pass "private planning fields removed"
fi

if sudo nginx -t >/dev/null 2>&1; then
  pass "nginx configuration"
else
  fail "nginx configuration"
fi

if [[ -n "$DOMAIN" ]]; then
  if [[ ! "$DOMAIN" =~ ^[A-Za-z0-9.-]+$ ]]; then
    fail "valid domain argument"
  else
    headers="$(curl -fsSI --proto '=https' --tlsv1.2 --max-time 20 "https://$DOMAIN/" || true)"
    for required in       "content-security-policy:.*connect-src 'none'"       "x-content-type-options:[[:space:]]*nosniff"       "x-frame-options:[[:space:]]*DENY"       "referrer-policy:[[:space:]]*no-referrer"       "strict-transport-security:"; do
      if printf '%s\n' "$headers" | grep -Eiq "$required"; then
        pass "header $required"
      else
        fail "header $required"
      fi
    done
  fi
fi

if (( FAILED != 0 )); then
  exit 1
fi
printf 'Security verification completed successfully.\n'
