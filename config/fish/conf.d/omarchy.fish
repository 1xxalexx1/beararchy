# Beararchy fish layer drop-in, installed by omarchy-setup-beararchy-fish.
# Never edit the user's config.fish; conf.d files load alongside it.

set -q OMARCHY_PATH; or set -gx OMARCHY_PATH /usr/share/omarchy
source $OMARCHY_PATH/default/fish/rc.fish
