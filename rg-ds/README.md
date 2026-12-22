# HammerDeck DS (Anbernic RG DS)

HammerDeck's look on the Anbernic RG DS, made for the Nintendo DS: a layer on top of
[Batocera](https://batocera.org), which runs the RG DS. HammerDeck itself (Bazzite) is
PC-only, and the RG DS has an ARM chip, so this is not the HammerDeck OS: it's the
HammerDeck theme, start-up video and settings on a Batocera card. Batocera updates
don't remove it.

![The system carousel and a game list](preview.png)

| What | |
|---|---|
| `hammerdeck-ds/` | The menu theme: the forge from the HammerDeck intro, red neon panels, and the systems' names in the HammerDeck metal lettering. Made for the 640x480 top screen. Systems without a HammerDeck logo use Batocera's own (from its built-in Carbon theme). |
| `splash/hammerdeck.mp4` | The first 6 seconds of the HammerDeck intro (the hammer striking the anvil) at 640x480, played while the RG DS starts (Batocera loads the menu only once it ends). `hammerdeck.png` is one frame of it, for boards that show a picture. |
| `boot/` | `boot-custom.sh`, on the card's BATOCERA partition (Batocera runs it first thing at start-up and keeps it through updates). It puts `hammerdeck/boot-logo.png` in place of Batocera's logo, both the boot logo (on the top screen while the start-up video plays on the bottom one) and the menu's loading screen. It also has the menu wait for the bottom screen, which comes back slowly after the video: otherwise the menu starts on the top screen alone, then Batocera closes it and starts it again, which made a black screen and a slower start. |
| `install-to-card` | Copies both onto a Batocera card and sets it up DS-first: the HammerDeck theme, starting on the Nintendo DS, and DraStic for DS games (full speed with both screens). Games, saves and BIOS files are left alone. |

| `pick-games.py`, `sync-games` | The games: `pick-games.py` picks one copy of each game from RetroDECK's ROMs on this PC (USA first; no demos, Download Station videos, event carts, protos or multi-game packs, except Nintendo's own), and `sync-games` makes the card match, copying what's missing and removing the rest (only files this PC also has, so nothing is lost). |

**Look:** in the style of the CoinOPS theme. Each system's screen shows its artwork full-screen with its real logo, a red neon line and the game count over a dark-red fade, and its game list sits over the same artwork, darkened. `install-to-card` copies the artwork and logos from the CoinOPS theme installed in RetroDECK on this PC (they're CoinOPS's and the characters are Nintendo's, so they aren't kept in this repo). Without CoinOPS, the screens fall back to the forge and the HammerDeck lettering. See `preview-coinops-style.png`.

To set up a card: put it in this computer, then

```bash
pkexec rg-ds/install-to-card
```

and for the games (`--dry-run` first shows what would change):

```bash
rg-ds/pick-games.py ~/.local/state/hammerdeck/rg-ds-plan.json
pkexec rg-ds/sync-games ~/.local/state/hammerdeck/rg-ds-plan.json /run/media/$USER/SHARE
```

Batocera hides systems with no games, so the carousel shows only what's on the card.

**Artwork:** `python3 branding/make_rgds_theme.py` draws it all (backgrounds, panels,
logos, fonts, start-up video) from `branding/source/hammerdeck-intro.mp4` and the
wallpaper's lettering (`branding/forge.py`). The theme's XML is written by hand.
Font: Rajdhani, the HammerDeck OS lettering (Open Font License); the HammerDeck lettering in the artwork is Chakra Petch.

**Limit:** Batocera's menu uses only the top screen; the bottom one stays dark until a
game starts. Showing something there while browsing would take changes to Batocera's
EmulationStation itself.
