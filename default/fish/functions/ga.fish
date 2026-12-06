# Create a new worktree and branch from within current git directory.
# (port of default/bash/fns/worktrees)

function ga --description 'Create a new git worktree and branch from the current directory'
  if test -z "$argv[1]"
    echo "Usage: ga [branch name]"
    return 1
  end

  set -l branch "$argv[1]"
  set -l base (path basename "$PWD")
  set -l slug (string replace -a / -- - "$branch")
  set -l wt_path "../$base--$slug"

  git worktree add -b "$branch" "$wt_path"; or return 1
  mise trust "$wt_path"
  builtin cd "$wt_path"; or return 1
end

function gd --description 'Remove the current worktree and its branch'
  if gum confirm "Remove worktree and branch?"
    set -l cwd "$PWD"
    set -l worktree (path basename "$cwd")

    # split on first `--`
    set -l root (string split -m 1 -- -- "$worktree")[1]

    # Protect against accidentally nuking a non-worktree directory
    if test "$root" != "$worktree"
      set -l branch (git branch --show-current 2>/dev/null)
      builtin cd "../$root"; or return 1
      git worktree remove "$cwd" --force; or return 1
      if test -n "$branch"
        git branch -D "$branch"
      end
    end
  end
end
