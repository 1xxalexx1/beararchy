#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

# omarchy-models-fit turns the engine's `list --json` into a plain table,
# sorted so the recipes that fit come first, with the best of each kind
# marked. The engine is stubbed with a canned catalog; nothing here needs a
# TTY, a compositor or a real omarchy-local-ai.

wrapper_dir=$(mktemp -d)
trap 'rm -rf "$wrapper_dir"' EXIT

cat >"$wrapper_dir/list.json" <<'JSON'
[
  {"id": "deepseek-v4p1-flash", "kind": "text", "memory_gib": 141, "context": 262144, "decode_tok_s": 74, "fits": false},
  {"id": "qwen3.8-27b-gufo", "kind": "text", "memory_gib": 21.2, "context": 131072, "decode_tok_s": 41.5, "fits": true, "best": true},
  {"id": "image-maker", "kind": "image", "memory_gib": 12, "fits": true, "best": true},
  {"id": "mystery-model", "kind": "text"}
]
JSON

cat >"$wrapper_dir/omarchy-local-ai" <<EOF
#!/bin/bash
if [[ \$1 == "list" ]]; then
  cat "$wrapper_dir/list.json"
  exit 0
fi
exit 1
EOF
chmod +x "$wrapper_dir/omarchy-local-ai"

fit() {
  PATH="$wrapper_dir:$PATH" "$ROOT/bin/omarchy-models-fit" "$@"
}

output=$(fit </dev/null)
[[ $(head -1 <<<"$output" | awk '{ print $1, $2, $3, $4, $5, $6, $7 }') == "RECIPE KIND MEM_GIB CONTEXT TOK_S FITS BEST" ]] || fail "the table has a header row" "$output"
pass "the table has a header row"

# Fitting recipes keep their catalog order and come first; the one that
# doesn't fit goes last.
[[ $(awk 'NR > 1 { print $1 }' <<<"$output" | tr '\n' ' ') == "qwen3.8-27b-gufo image-maker mystery-model deepseek-v4p1-flash " ]] \
  || fail "recipes are sorted fitting ones first" "$output"
pass "recipes are sorted fitting ones first"

row() {
  awk -v recipe="$1" '$1 == recipe { print $6, $7 }' <<<"$output"
}
[[ $(row qwen3.8-27b-gufo) == "yes *" ]] || fail "the best fitting recipe is marked and fits" "$output"
[[ $(row deepseek-v4p1-flash) == "no " ]] || fail "a recipe that does not fit says no" "$output"
[[ $(row mystery-model) == "? " ]] || fail "a recipe the catalog did not measure says so" "$output"
pass "fits and best columns read yes, no, ? and *"

# The columns the + list shows: memory, context and decode speed, with a
# dash where the catalog measured nothing.
[[ $(awk '$1 == "image-maker" { print $3, $4, $5 }' <<<"$output") == "12 - -" ]] || fail "unmeasured columns are dashes" "$output"
[[ $(awk '$1 == "qwen3.8-27b-gufo" { print $3, $4, $5 }' <<<"$output") == "21.2 131072 41.5" ]] || fail "measured columns show their numbers" "$output"
pass "memory, context and speed columns show numbers or dashes"

# --json passes the engine's own listing through untouched.
if ! fit --json </dev/null | diff - "$wrapper_dir/list.json" >/dev/null; then
  fail "--json passes the listing through" "$(fit --json </dev/null)"
fi
pass "--json passes the listing through"

# The routed command reaches the same table.
[[ $(PATH="$wrapper_dir:$PATH" "$ROOT/bin/omarchy" models fit </dev/null) == "$output" ]] \
  || fail "omarchy models fit routes to the same table"
pass "omarchy models fit routes to the same table"

# An empty catalog is said so, not rendered as a bare header.
printf '[]\n' >"$wrapper_dir/list.json"
[[ $(fit </dev/null) == "(no recipes)" ]] || fail "an empty catalog says there are no recipes"
pass "an empty catalog says there are no recipes"

# A listing that fails is a failure, not an empty table.
printf '#!/bin/bash\nexit 1\n' >"$wrapper_dir/omarchy-local-ai"
if fit >/dev/null 2>/dev/null; then
  fail "a failed listing exits nonzero"
fi
pass "a failed listing exits nonzero"

# Without the engine there is nothing to list: say so and exit 1.
empty_dir=$(mktemp -d)
if PATH="$empty_dir" "$ROOT/bin/omarchy-models-fit" >/dev/null 2>"$wrapper_dir/missing.err"; then
  fail "a missing engine exits nonzero"
fi
[[ $(<"$wrapper_dir/missing.err") == *omarchy-local-ai* ]] || fail "a missing engine says so" "$(cat "$wrapper_dir/missing.err")"
pass "a missing engine says so and exits 1"
