# Fish completion for the omarchy dispatcher (and its `o` alias), replacing
# the readline completer in default/bash/completions. This file must stay
# pure `complete` lines: fish parses completion files without executing them,
# so the helper lives in functions/__omarchy_cmd_complete.fish.

complete -c omarchy -f -a '(__omarchy_cmd_complete)'
complete -c o -f -a '(__omarchy_cmd_complete)'
