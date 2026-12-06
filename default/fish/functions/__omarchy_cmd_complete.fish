# Candidates for omarchy subcommand completion (see
# default/fish/completions/omarchy.fish). Runs bin/omarchy-cmd-complete, the
# same bash completer the terminal's Tab used before, so both shells offer
# identical words. Cost: one bash subprocess per Tab press on an omarchy
# command line; bash paid a similar price loading its completion machinery.
#
# Known gap: dynamic value completers (themes, fonts) return names
# bash-escaped for readline; multiword names (like "Delta Corps Priest 1")
# may complete with the escape characters visible in fish.

function __omarchy_cmd_complete --description 'Complete omarchy subcommands via omarchy-cmd-complete'
  # (commandline -opc) holds the words before the one being completed; fish
  # gives us that word separately, and omarchy-cmd-complete wants it last
  # (empty when completing the next word).
  set -l args (commandline -opc)[2..-1]
  set -l cur (commandline -ct)
  if test (count $cur) -eq 0
    set -a args ''
  else
    set -a args "$cur[1]"
  end

  set -l candidates
  if type -q omarchy-cmd-complete
    set candidates (omarchy-cmd-complete $args)
  else if set -q OMARCHY_PATH[1]; and test -x $OMARCHY_PATH/bin/omarchy-cmd-complete
    set candidates ($OMARCHY_PATH/bin/omarchy-cmd-complete $args)
  end

  if test (count $candidates) -gt 0
    printf '%s\n' $candidates
  else
    # Like bash's `complete -o default`: offer file names when the completer
    # has nothing for this word.
    __fish_complete_path (test (count $cur) -eq 0; and echo ''; or echo "$cur[1]")
  end
end
