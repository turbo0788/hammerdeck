# HammerDeck: fastfetch in HammerDeck red with the hammer-and-anvil emblem.
# Loads after Bazzite's bazzite-neofetch.sh and replaces its aliases.
if [ -f /usr/share/hammerdeck/fastfetch.jsonc ]; then
    alias fastfetch='/usr/bin/fastfetch --color "38;2;230;30;40" -c /usr/share/hammerdeck/fastfetch.jsonc'
    alias neofetch='fastfetch'
    alias neowofetch='fastfetch'
fi
