# Name the herdr tab after the working directory, at startup and whenever it
# changes. A tab the user named is left alone: only herdr's default number, or
# the name recorded by the last automatic rename, is replaced.
# (port of default/bash/fns/herdr's PROMPT_COMMAND hook; fish registers a
# fish_prompt event handler instead, only when running inside herdr)

if set -q HERDR_TAB_ID; and test -n "$HERDR_TAB_ID"
  set -l state_home (set -q XDG_STATE_HOME; and echo $XDG_STATE_HOME; or echo $HOME/.local/state)
  set -g _herdr_tab_state "$state_home/omarchy/herdr/tabs/$HERDR_TAB_ID"

  function _herdr_tab_name --on-event fish_prompt
    if test "$PWD" != "$_herdr_tab_dir"
      set -g _herdr_tab_dir $PWD
      set -q _herdr_tab_seq; or set -g _herdr_tab_seq 0
      set -g _herdr_tab_seq (math $_herdr_tab_seq + 1)

      set -l name (path basename "$PWD")
      set -l seq "$fish_pid:$_herdr_tab_seq"
      mkdir -p (path dirname "$_herdr_tab_state")
      printf '%s\n' "$seq" >"$_herdr_tab_state.seq"

      begin
        flock -x 9
        if test (cat "$_herdr_tab_state.seq" 2>/dev/null) = "$seq"
          set -l label (herdr tab get "$HERDR_TAB_ID" 2>/dev/null | jq -r '.result.tab.label')

          if string match -qr '^[0-9]+$' -- "$label"; or test "$label" = (cat "$_herdr_tab_state" 2>/dev/null)
            _herdr_tab_rename (test -n "$name"; and echo "$name"; or echo /)
          end
        end
      end 9>>"$_herdr_tab_state.lock" </dev/null >/dev/null 2>&1 &
    end
  end
end
