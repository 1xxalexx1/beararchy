#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT
mkdir -p "$tmp_dir/bin" "$tmp_dir/home"
log="$tmp_dir/log"

# gum answers from $GUM_ANSWER; GUM_STATUS non-zero is Ctrl+C or no terminal.
cat >"$tmp_dir/bin/gum" <<'STUB'
#!/bin/bash
[[ ${GUM_STATUS:-0} == 0 ]] || exit "$GUM_STATUS"
printf '%s\n' "$GUM_ANSWER"
STUB
cat >"$tmp_dir/bin/omarchy-install-service-tailscale" <<'STUB'
#!/bin/bash
echo installed >>"$TS_LOG"
exit "${INSTALL_STATUS:-0}"
STUB
chmod +x "$tmp_dir/bin"/*

ask() {
  HOME="$tmp_dir/home" PATH="$tmp_dir/bin:$ROOT/bin:$PATH" TS_LOG="$log" "$@" \
    "$ROOT/bin/omarchy-setup-tailscale" >/dev/null 2>&1
}
done_marker="$tmp_dir/home/.local/state/omarchy/done/tailscale-prompt"

GUM_ANSWER="Skip, I don't want Tailscale" ask env
[[ -f $done_marker ]] || fail "skipping is remembered"
[[ ! -e $log ]] || fail "skipping installs nothing"
pass "skip is remembered and installs nothing"

GUM_ANSWER="Set up Tailscale" ask env
[[ ! -e $log ]] || fail "an answered question is not asked again"
pass "an answered question is not asked again"

rm -f "$done_marker"
GUM_ANSWER="Set up Tailscale" ask env
[[ $(cat "$log") == installed && -f $done_marker ]] || fail "accepting runs the installer and is remembered"
pass "accepting runs the installer and is remembered"

rm -f "$done_marker" "$log"
GUM_ANSWER="Set up Tailscale" INSTALL_STATUS=1 ask env || true
[[ ! -f $done_marker ]] || fail "a failed setup is asked again next time"
pass "a failed setup stays open"

rm -f "$done_marker" "$log"
GUM_STATUS=130 ask env || true
[[ ! -f $done_marker && ! -e $log ]] || fail "Ctrl+C or no terminal changes nothing"
pass "Ctrl+C or no terminal leaves the question open"
