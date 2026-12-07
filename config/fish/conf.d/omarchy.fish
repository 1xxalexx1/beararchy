# Beararchy fish layer drop-in, installed by omarchy-setup-beararchy-fish.
# Never edit the user's config.fish; conf.d files load alongside it.

# fish login shells skip /etc/profile.d, so OMARCHY_PATH and the PATH changes
# the bash layer gets from env-bootstrap are missing outside a graphical (uwsm)
# session: over SSH or on a tty, and always when the checkout is dev-linked.
# env-bootstrap is plain sh; run it once in bash and copy the results back.
if not set -q _OMARCHY_ENV_BOOTSTRAPPED; and test -r /usr/share/omarchy/default/bash/env-bootstrap
    set -l boot (bash -c '. /usr/share/omarchy/default/bash/env-bootstrap; printf "%s\n%s\n" "$OMARCHY_PATH" "$PATH"' 2>/dev/null)
    if test (count $boot) -ge 2
        set -gx OMARCHY_PATH $boot[1]
        set -gx PATH (string split : -- $boot[2])
        set -gx _OMARCHY_ENV_BOOTSTRAPPED 1
    end
end

set -q OMARCHY_PATH; or set -gx OMARCHY_PATH /usr/share/omarchy

# A session started before the checkout was dev-linked still carries the old
# OMARCHY_PATH (the package's), which has no fish layer. /etc/omarchy.conf is
# what dev-link writes; trust it over the stale inherited value.
if not test -r $OMARCHY_PATH/default/fish/rc.fish; and test -r /etc/omarchy.conf
    set -l linked (string replace -rf '^export OMARCHY_PATH="?([^"]*)"?$' '$1' </etc/omarchy.conf | head -n 1)
    if test -n "$linked"; and test -r $linked/default/fish/rc.fish
        set -gx OMARCHY_PATH $linked
        contains -- $linked/bin $PATH; or set -gx PATH $linked/bin $PATH
    end
end

test -r $OMARCHY_PATH/default/fish/rc.fish; and source $OMARCHY_PATH/default/fish/rc.fish
