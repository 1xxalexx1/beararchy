# Rename the current herdr tab and record the name, so the fish_prompt hook in
# _herdr_tab_name.fish knows it wasn't typed by the user and may replace it later
# (port of default/bash/fns/herdr)
# Usage: _herdr_tab_rename <name>

function _herdr_tab_rename
  mkdir -p (path dirname "$_herdr_tab_state")
  echo "$argv[1]" >"$_herdr_tab_state"
  herdr tab rename "$HERDR_TAB_ID" "$argv[1]" >/dev/null
end
