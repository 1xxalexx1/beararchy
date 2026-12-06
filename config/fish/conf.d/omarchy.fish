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
source $OMARCHY_PATH/default/fish/rc.fish
