# Port of default/bash/aliases. Simple aliases stay aliases; aliases with
# logic (eff, sff, zd, open, n) become functions. Same names as bash.

# File system
if type -q eza
  alias ls 'eza -lh --group-directories-first --icons=auto'
  alias lsa 'ls -a'
  alias lt 'eza --tree --level=2 --long --icons --git'
  alias lta 'lt -a'
end

if test "$TERM" = xterm-kitty
  # The preview command is single-quoted on purpose: fzf runs it with a shell,
  # so $(file ...) and the kitty placeholder variables must reach it literally.
  function ff --description 'Fuzzy-find files with kitty image previews'
    fzf --preview 'case $(file --mime-type -b {}) in image/*) kitty icat --clear --transfer-mode=memory --stdin=no --place=${FZF_PREVIEW_COLUMNS}x${FZF_PREVIEW_LINES}@0x0 {} ;; *) bat --style=numbers --color=always {} ;; esac' $argv
  end
else
  function ff --description 'Fuzzy-find files'
    fzf --preview 'bat --style=numbers --color=always {}' $argv
  end
end

function eff --description 'Open a file found with ff in the editor'
  set -l file (ff)
  if test -n "$file"
    # EDITOR is "omarchy-launch-editor --inline"; fish does not word-split
    # variables, so split it into a command and its flag.
    set -l editor (string split ' ' -- $EDITOR)
    $editor[1] $editor[2..] "$file" $argv
  end
end

function sff --description 'Fuzzy-find and scp the most recently modified file'
  if test (count $argv) -eq 0
    echo "Usage: sff <destination> (e.g. sff host:/tmp/)"
    return 1
  end
  set -l file (find . -type f -printf '%T@\t%p\n' | sort -rn | cut -f2- | ff)
  if test -n "$file"
    scp "$file" "$argv[1]"
  end
end

if type -q zoxide
  function zd --description 'cd through zoxide, showing where z jumps land'
    if test (count $argv) -eq 0
      builtin cd ~
    else if test -d "$argv[1]"
      builtin cd "$argv[1]"
    else if not z $argv
      echo "Error: Directory not found"
      return 1
    else
      printf "\U000F17A9 "
      pwd
    end
  end

  function cd --wraps zd --description 'cd via zoxide'
    zd $argv
  end
end

function open --description 'Open files and URLs with the desktop opener'
  xdg-open $argv >/dev/null 2>&1 &
  disown
end

# Directories
alias .. 'cd ..'
alias ... 'cd ../..'
alias .... 'cd ../../..'

# Tools
alias o omarchy
alias a 'omarchy-agent --inline'
alias c 'opencode --auto'
alias cx 'printf "\033[2J\033[3J\033[H"; and claude --permission-mode auto'
alias cy 'codex --approve-for-me'
alias ca 'agy --dangerously-skip-permissions'
alias d docker
alias r rails
alias t 'tmux attach; or tmux new -s Work'
alias h herdr
alias ic 'tdl c'
alias ix 'tdl cx'
alias icx 'tdl c cx'
alias mup 'MISE_MINIMUM_RELEASE_AGE=0 mise up'
function n --description 'nvim, opening the cwd when given no arguments'
  if test (count $argv) -eq 0
    command nvim .
  else
    command nvim $argv
  end
end

# Git
alias g git
alias gcm 'git commit -m'
alias gcam 'git commit -a -m'
alias gcad 'git commit -a --amend'
