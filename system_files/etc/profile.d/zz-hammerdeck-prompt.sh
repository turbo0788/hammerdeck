# HammerDeck terminal prompt: red [user@host], white [folder], then $ (or # for root).
# Only for interactive bash. Put your own PS1 in ~/.bashrc to override it.
if [ -n "${BASH_VERSION:-}" ] && [ -n "${PS1:-}" ]; then
    PS1='\[\e[1;31m\][\u@\h]\[\e[0m\] \[\e[97m\][\w]\[\e[0m\] \$ '
fi
