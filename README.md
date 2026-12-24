# HammerDeck

A console-style gaming OS built on [Bazzite](https://bazzite.gg):

- **Starts on the KDE desktop**, with SteamOS-style Gamemode (from Bazzite) one click away: "Boot to Game Mode" in the app menu
- **Batocera-style retro emulation** via RetroDECK (ES-DE frontend + emulators)
- **One-click Windows game installs**: double-click a game's setup `.exe` and it ends up in Steam, with artwork. Heroic, Faugus and Lutris are there too

HammerDeck is a [bootc](https://bootc.dev) image. GitHub builds it every day on top of the latest Bazzite, so every Bazzite fix is included automatically. This repo only holds the HammerDeck-specific changes.

> "HammerDeck" is a placeholder name. To rename it, change `IMAGE_NAME` in `image-template.env` and the image path in `disk_config/*.toml`.

---

## What's in this repo

| File | What it does |
|---|---|
| `Containerfile` | Picks the Bazzite base image and runs the build script |
| `build_files/build.sh` | Copies in HammerDeck's files, adds packages, enables services |
| `system_files/usr/share/hammerdeck/flatpaks.list` | **Apps to install.** Edit this to add/remove apps |
| `system_files/usr/libexec/hammerdeck/install-flatpaks.sh` | Installs the apps in the list after boot (only re-runs when the list changes) |
| `system_files/usr/lib/systemd/system/hammerdeck-flatpaks.service`, `.timer` | Runs the installer in the background two minutes after boot, so boot never waits for the network |
| `system_files/usr/libexec/hammerdeck/boot-mode` | Boot to Game Mode, the desktop or Retro Mode, Steam at startup on/off (see [Boot mode and speed](#boot-mode-and-speed)) |
| `system_files/usr/share/wayland-sessions/hammerdeck-retro.desktop` | The **HammerDeck Retro Mode** session |
| `system_files/usr/share/gamescope-session-plus/sessions.d/hammerdeck-retro` | Runs Retro Mode through Bazzite's Gamemode session runner, and goes to the desktop when ES-DE quits |
| `system_files/usr/libexec/hammerdeck/retro-session.sh` | Starts RetroDECK inside the Retro Mode session (after es-sync) |
| `system_files/usr/libexec/hammerdeck/es-sync` | Puts the Steam library and the HammerDeck menu (Game Mode, Desktop, Restart, Power Off, Scrape Game Art) into ES-DE |
| `system_files/usr/libexec/hammerdeck/retro-input` | Keyboard controls for the PS2, PS3, Xbox and 3DS emulators in Retro Mode when no controller is connected (see Retro Mode) |
| `system_files/usr/libexec/hammerdeck/retro-edit` | Hold Select on a game in ES-DE to open its edit screen (edit or scrape one game) |
| `system_files/usr/libexec/hammerdeck/scraper`, `scraper-overlay` | The **background scraper** and its progress box (see Retro Mode) |
| `system_files/usr/libexec/hammerdeck/retro-clock` | Retro Mode's clock in 12-hour time (see Retro Mode) |
| `system_files/usr/share/hammerdeck/es-de/hammerdeck-es-de/` | The HammerDeck theme for ES-DE (Retro Mode's menu); `es-sync` copies it into RetroDECK |
| `system_files/usr/lib/hammerdeck/hdappinfo.py` | Reads game details for ES-DE from Steam's own files (`appinfo.vdf` and the library cache) |
| `system_files/usr/libexec/hammerdeck/es-splash`, `usr/share/hammerdeck/es-de/splash.svg` | HammerDeck's start-up screen for ES-DE, kept in place while RetroDECK starts |
| `system_files/usr/libexec/hammerdeck/es-launch` | Starts those from ES-DE. Steam games are handed to Game Mode |
| `system_files/usr/libexec/hammerdeck/pending-game`, `usr/lib/systemd/user/hammerdeck-pending-game.service` | When Game Mode starts: plays the game picked in ES-DE, then goes back to Retro Mode |
| `system_files/usr/libexec/hammerdeck/retro-mode` | Switches to Retro Mode (run by the "Retro Mode" tile in Steam and the app menu) |
| `system_files/usr/libexec/hammerdeck/user-setup` | Runs at login: creates the ROM/BIOS folders and adds the Retro Mode, RetroDECK and Install Windows Game tiles to Steam |
| `system_files/usr/libexec/hammerdeck/windows-installer` | The **Windows Game Installer** (see below) |
| `system_files/usr/lib/hammerdeck/` | Shared Python code: adding games to Steam (`hdsteam.py`) and drawing Steam artwork (`hdart.py`) |
| `image-template.env` | Image name, description, your GitHub username |
| `installer/` | The **installer ISO** (live USB), built by `.github/workflows/build-disk.yml`; adapted from Bazzite's (see `installer/README.md`) |
| `system_files/usr/bin/hammerdeck-update` | The **HammerDeck Update** app (see Updates below) |
| `system_files/usr/libexec/hammerdeck/system-update` | Checks for and installs updates for it, as root (started through systemd; `hammerdeck-update*.service`, `.timer`, polkit rule `hammerdeck-update.rules`) |

---

## Setup (one time)

1. **Create the GitHub repo.** Make a new repo named `hammerdeck` and upload these files. Then open the **Actions** tab and enable workflows.
2. **Set your username.** Replace `CHANGE-ME-github-username` with your GitHub username in `image-template.env` .
3. **Create a signing key.** The build fails without one. On any Linux machine with [cosign](https://docs.sigstore.dev/cosign/system_config/installation/), run this in the repo folder:
   ```bash
   COSIGN_PASSWORD="" cosign generate-key-pair
   ```
   - Commit `cosign.pub`.
   - Paste the contents of `cosign.key` into a repo secret named `SIGNING_SECRET` (Settings → Secrets and variables → Actions).
   - **Never commit `cosign.key`.**
4. **Run the build.** Push your changes (or click Actions → Build container image → Run workflow). The first build takes roughly 15–30 minutes.
5. **Make the package public.** Go to your GitHub profile → Packages → hammerdeck → Package settings, and set visibility to Public so machines can pull it without signing in.

## Putting it on a machine

HammerDeck comes in two versions. Pick the one that matches the machine's graphics card:

| Graphics card | Image |
|---|---|
| AMD or Intel | `ghcr.io/turbo0788/hammerdeck:latest` |
| NVIDIA (GTX 16 series or newer) | `ghcr.io/turbo0788/hammerdeck-nvidia:latest` |

Picked the wrong one? HammerDeck fixes it by itself: about 15 minutes after starting, and every 6 hours, it checks the graphics card. An NVIDIA card from the GTX 16 series or newer on the AMD/Intel version gets the NVIDIA version; an NVIDIA version on a machine whose only NVIDIA card is older (GTX 10 series and before, which NVIDIA's current driver doesn't run) gets the AMD/Intel version. It downloads in the background and asks for a restart; apps, games and settings stay. It switches only once each way, so switching back by hand sticks, and `sudo touch /etc/hammerdeck/no-gpu-switch` turns it off.

**Easiest: the HammerDeck installer (USB stick).** No Bazzite needed.
1. **Build the installer.** On GitHub: Actions → **Build installer ISO** → Run workflow. Pick the edition and click Run. It takes about 45–60 minutes.
2. **Download it.** Open the finished run; under **Artifacts**, download `HammerDeck-AMD-Intel-<date>` or `HammerDeck-NVIDIA-<date>` (a zip with the `.iso` and its checksum inside). Artifacts are kept 30 days; build a fresh one any time.
3. **Write it to a USB stick** (32 GB or bigger; it gets wiped) with [Fedora Media Writer](https://fedoraproject.org/workstation/download) or [balenaEtcher](https://etcher.balena.io/): pick the `.iso` and the stick.
4. **Boot from the stick.** Plug it in, power on and open the boot menu (F12 on Dell, F11/F8/Esc on others) and pick the USB stick. The machine must start in UEFI mode (not "Legacy/CSM").
5. **Install.** A live desktop starts with a welcome window: click **Install HammerDeck**. The installer asks for the language, the disk (it can wipe the whole disk, or use free space next to Windows), and your user name and password. Installing needs no internet: the system and the bundled apps are on the stick.
6. **Restart** and take the stick out. With Secure Boot on, the first start shows a blue "MOK management" screen once: choose **Enroll MOK → Continue → Yes**, type the password `universalblue`, and reboot. (This lets the HammerDeck/Bazzite kernel start with Secure Boot. Or turn Secure Boot off in the firmware settings instead.)
7. HammerDeck starts. Updates come from GitHub like on any HammerDeck (HammerDeck Update).

**Or: install Bazzite first, then switch to HammerDeck.**
1. Install Bazzite (KDE). Pick the NVIDIA build on bazzite.gg if the machine has an NVIDIA card.
2. Open Konsole and run the switch command for your card, with `; echo FINISHED-CODE=$?` on the end:
   ```bash
   sudo bootc switch ghcr.io/turbo0788/hammerdeck:latest; echo FINISHED-CODE=$?
   ```
3. **Wait for `FINISHED-CODE=0`.** After the download, bootc still has to finish setting up ("Deploying"). If you reboot before that, the switch is lost.
4. Run `systemctl reboot`. On first boot (with internet), the bundled apps install in the background. This takes about 5 minutes.

To go back to plain Bazzite, pick the previous entry in the boot menu.

## Branding

HammerDeck's look is red and black with forged-metal lettering. **The forge look** comes from the default wallpaper (`branding/source/wallpaper-forge.jpg`): its HAMMERDECK lettering is redrawn in code by `branding/forge.py` (Chakra Petch Bold from Google Fonts, Open Font License, widened a little, with a brushed gunmetal face, a bright bevel, a red-hot rim and a red glow), and its hammer striking the anvil is cut out of the picture (masks made by `branding/make_forge_masks.py`). They're used for the boot screen's logo, Retro Mode's header, system logos and start-up screen, the Steam start-up and sleep videos and the title on the Neon and Stone wallpapers. The small icon is the **HammerDeck emblem**: a sledgehammer striking a neon anvil, sparks and glowing pixels flying off the blow, and circuit traces (and a chip) running through the metal. It's drawn in code (`branding/make_bootscreen.py`) and stays for the icons (start-menu button, app icon, KDE loading screen), because the forge picture turns into a smudge at icon size. The older HD shield artwork was made with Google Gemini; only the "HammerDeck Classic" wallpaper still uses it.

| What | Where it shows |
|---|---|
| Name "HammerDeck" | About screen, `fastfetch`, boot menu |
| HammerDeck emblem (`branding/make_logo.py`) | About screen, start-menu button, KDE loading screen, notifications, Portal, app icon (`hammerdeck-logo`), and a white version for one-colour spots |
| Wallpaper (4K: the forge artwork, a hammer striking the HAMMERDECK anvil; the neon emblem is "HammerDeck Neon" and "HammerDeck Stone", the earlier art "HammerDeck Classic" in the picker) | Desktop, lock screen, login screen |
| Boot screen: the computer's own firmware logo (the one it shows at power-on) stays on screen with a small spinner, and the HAMMERDECK lettering at the bottom (Plymouth's "bgrt" theme), so there's no jump to a different screen | While the machine starts and shuts down |
| Animated boot screen (4K, compact: on black, a streak of light flashes across, the hammer strikes with a flash, a small neon emblem and HAMMERDECK OS light up, "SYSTEM INITIALIZING..." and a short progress bar) | Installed but not used since the firmware-logo screen; see `build_files/branding.sh` section 6 to bring it back |
| Shutdown screen (the same scene, "SHUTTING DOWN...", the neon flickers out, fade to black) | Full screen while shutting down or restarting |
| Startup video (4K, 5 s: a streak of light with a whoosh, the wallpaper's hammer drops onto the HAMMERDECK anvil with a flash and an anvil clang, the blow lights the anvil's cracks up, the bar fills, a chime) | Steam Gamemode startup |
| Sleep video (1 s: the neon emblem flickers out) | Steam Gamemode suspend |
| Welcome banner | Every new terminal |

**How the artwork is made:** the originals live in `branding/source/`:

| File | What it is |
|---|---|
| `asset-sheet.jpg` | Gemini asset sheet (HD shield + HAMMERDECK OS lettering) |
| `boot-splash.mp4` | Gemini animation of the anvil building itself. Was the boot screen until the 4K redraw; kept for reference |
| `startup-video.mp4` | Gemini hammer-strikes-the-anvil animation. Was the Steam Gaming Mode startup video until the 4K redraw; kept for reference |
| `wallpaper.png` | Classic wallpaper artwork ("HammerDeck Classic" in the wallpaper picker): the Gemini HAMMERDECK wallpaper with the Steam Deck parts removed and the Adobe Firefly handheld's controls (Y/X/B/A, stick, grip light, D-pad) put in. Assembled once by hand. |
| `wallpaper-forge.jpg` | The default wallpaper's artwork (2576x1449): the hammer striking the HAMMERDECK anvil in a red-lit forge, with the brand logos on the hammer head painted out. `make_forge_wallpaper.py` scales it to 4K. |
| `emblem-sheet.png` | The Adobe Firefly sheet those controls came from |

`python3 branding/make_forge_wallpaper.py` makes the default 4K wallpaper (`build_files/branding/wallpaper.png`, used on the desktop, lock and login screens, the installer and as the background of the Steam tiles) and its OLED drift copies from the forge artwork in `branding/source/wallpaper-forge.jpg` (the hammer striking the HAMMERDECK anvil; the brand logos that were on the hammer head are painted out). `python3 branding/make_wallpaper.py` draws the earlier wallpaper, now "HammerDeck Neon" in the wallpaper picker (`wallpaper-neon.png`), in the boot screen's style: the neon emblem and HAMMERDECK on dark stone, faint circuit traces, embers. `python3 branding/make_logo.py` makes the logo files from the emblem (`hammerdeck-logo*.png/svg`, the white version, the fallback boot-screen watermark) and the terminal's text emblem (`logo.txt`). `python3 branding/prepare_assets.py` now only scales the classic wallpaper to 4K (`wallpaper-classic.png`). `python3 branding/make_bootscreen.py` draws the boot and shutdown screen at 4K as a few layers (the emblem's metal, neon and glow drawn full size and shrunk into a compact layout on black, title, subtitles, progress bar, the streak of light and the strike flash) into `build_files/branding/plymouth/` and writes their positions into `build_files/plymouth/hammerdeck.script`, which animates them. It needs the Orbitron and Roboto fonts from github.com/google/fonts (`HD_ORBITRON`, `HD_ROBOTO`). The whole screen is about 0.6 MB, so it fits in the boot image without slowing the start-up (the old video frames were 85 MB). `python3 branding/make_steam_videos.py` animates the same layers into the Steam Game Mode startup and sleep videos (`build_files/branding/startup.webm`, `suspend.webm`), with sounds made in numpy. `python3 branding/make_bootsplash.py` draws the disk-password box. `python3 branding/make_esde_theme.py` makes the ES-DE theme's pictures (background, neon panels, header, logos) and Retro Mode's start-up screen from the same layers, plus its navigation sounds; it needs the Exo 2 font (`HD_EXO2`, the Bold Condensed file). The theme's XML is written by hand. Commit and push, and the next build uses them.

**App icons** (the tiles in `build_files/icons/`, used by the HammerDeck icon theme): a metal frame, a panel in each tile's own colour and one big neon symbol, so they can be told apart at taskbar size. `python3 branding/make_icons.py` draws them all; `build_files/icons/map.txt` says which icon names each one stands in for. Branded apps (Steam, Discord, Heroic, Lutris, Firefox, RetroDECK, Steam game shortcuts, ...) keep their own logo, which is what people recognise, but inside an empty HammerDeck tile (`build_files/icons/frame.png`): `icon-frames` does that for each user at login and whenever an app is installed or removed, into `~/.local/share/icons/HammerDeck`. Everything else in the icon theme (folders, file types, toolbar, tray and settings icons, KDE's own apps) is Breeze Dark with its blue turned HammerDeck red, done in the image build by `build_files/recolor_icons.py`; pick another icon theme and all of it goes back to normal. After changing a tile, run `python3 branding/make_steam_art.py` (the Retro Mode and Install Windows Game artwork in Steam uses two of them). A few launchers point at a picture file instead of an icon name, which the theme can't override; `apply-theme.sh` points them at their HammerDeck icon at each desktop login, but only while they still use their original picture.

**To swap in new artwork:** replace a file in `branding/source/` and re-run the script, adjusting the crop boxes in it if the layout changed. You can also drop a finished file straight into `build_files/branding/` with the same name.

**Keep Valve's Steam Deck out of the artwork.** A recognizable Steam Deck in the branding, combined with the "Deck" name, could look like an official Valve product.

### Desktop theme

The KDE desktop uses the **HammerDeck** Global Theme: Breeze's shapes in HammerDeck's red and black, so everything matches.

| Part | Look |
|---|---|
| Colours (`HammerDeck.colors`) | Pure black backgrounds (OLED-friendly); red selections, focus and highlights |
| Taskbar | Full width along the bottom, like Windows 11: start button and apps in the middle, CPU/GPU readout in the left corner, tray and clock in the right corner |
| Start menu (`org.hammerdeck.startmenu`) | Opens centered: search box, pinned apps grid (right-click to pin or unpin), "All apps" A to Z, recent games and files, power buttons. The Windows key opens it too |
| CPU/GPU readout (`org.hammerdeck.readout`) | Temperature and usage; turns red at 85 °C. On laptops with two graphics chips it shows the separate (NVIDIA) one only while it's awake, so reading it never keeps it from sleeping. Right-click: temperatures, usage, hide, System Monitor. **CPU and GPU Readout** in the app menu turns it on or off |
| Panels, popups, notifications, tooltips (Plasma theme `hammerdeck`) | Breeze's rounded shapes, pure black, with a soft red glow |
| Window borders | Dark title bars, a red glow around windows, red close button on hover |
| Konsole | `HammerDeck` colour scheme, red and white on black |

New users get it by default. Existing users get it **once** on their next desktop login; the old taskbar is swapped for the HammerDeck one then (its pinned apps are kept, and the old layout is saved: `/usr/libexec/hammerdeck/desktop-dock --restore` puts it back). After that it's normal KDE settings, so anyone can change it under System Settings → Colors & Themes.

Files:

| What | Where |
|---|---|
| Colours | `system_files/usr/share/color-schemes/HammerDeck.colors` |
| Panel and popup theme | `system_files/usr/share/plasma/desktoptheme/hammerdeck/`; the glow artwork is made from Breeze's at build time by `build_files/theme/glow_theme.py` |
| Dock layout | `system_files/usr/share/hammerdeck/dock-layout.js`, applied once by `system_files/usr/libexec/hammerdeck/desktop-dock` |
| Start menu and readout widgets | `system_files/usr/share/plasma/plasmoids/org.hammerdeck.*` |
| Konsole | `system_files/usr/share/konsole/HammerDeck.colorscheme` |
| Global Theme settings and preview | `build_files/theme/` |
| Install steps | Section 7 of `build_files/branding.sh` |

To change a colour, edit the `.colors` file (`R,G,B` values) and keep `desktoptheme/hammerdeck/colors` the same.

### Where "Bazzite" was replaced, and where it stays on purpose

Replaced with HammerDeck (display text only, safe):

| Where | What changed |
|---|---|
| OS name | About screen, boot menu, `fastfetch` |
| KDE "About this System" | Name, logo, website |
| Welcome app | Now "HammerDeck Portal" |
| `fastfetch` | hammer-and-anvil text emblem in red, white and grey, HammerDeck image name |
| Terminal welcome banner | Says Welcome to HammerDeck |
| Logos | Boot screen, KDE loading screen, start-menu button; on the installer USB: boot screen, wallpaper, installer icon and header, red buttons |
| Computer name | `hammerdeck` on new installs. Existing machines still called "bazzite" are renamed once; a name you picked yourself is never touched |

Left as Bazzite on purpose:

| What | Why |
|---|---|
| The internal system ID (`ID=bazzite`), `/usr/share/ublue-os/image-info.json` and `bazzite-*` file names | Updates, `ujust` and hardware fixes check for these, so changing them could break things |
| Text inside `ujust` commands | The messages are mixed in with the logic |
| Bazzite news popups | They're real news about the system HammerDeck is built on |
| Links to Bazzite docs, Discord and forums | That's where real support for the base system lives |

To turn the Steam videos off on a machine: `ujust configure-override-videos disable`.

## Retro Mode

Retro Mode turns the machine into a Batocera-style retro console: ES-DE (from RetroDECK) runs full screen with no Steam in the way.

- **From the desktop:** "Retro Mode" in the app menu opens ES-DE full screen right on the desktop. Nothing logs out: quitting ES-DE (or HammerDeck → Desktop) puts you back on the desktop as you left it, and Steam games picked in ES-DE start in the desktop Steam client.
- **From Game Mode:** the **Retro Mode** tile in your Steam library switches to Retro Mode's own console-style session.
- **Getting out:** the **HammerDeck** system in ES-DE has Game Mode, Desktop, Restart and Power Off. Quitting ES-DE (Start → Quit) goes to the desktop, not Steam.
- **Starting in it, like Batocera:** "Boot to Retro Mode" in the app menu (see [Boot mode and speed](#boot-mode-and-speed)).
- **Just want to play retro games inside Gamemode?** The **RetroDECK** tile in Steam runs ES-DE as a normal game, with the Steam overlay.

**Steam and PC games in ES-DE:** each time Retro Mode starts, `es-sync` adds two systems: **Steam** (every installed Steam game, Linux or Windows/Proton) and **PC Games** (the non-Steam games in your Steam library: from the Windows Game Installer, or Heroic/Lutris games added to Steam with their "Add to Steam" option). Cover art, logos and backgrounds come from Steam's own cache, and so do the game details ES-DE shows (description, developer, publisher, genre, release date, Steam review score as stars, single- or multiplayer), so there's nothing to scrape. Details only fill empty fields, so anything you edit in ES-DE stays. A game you've never opened in the Steam library may have no description yet. Uninstalled games drop off on the next start. When ES-DE was opened on the desktop, picking one just starts it in Steam on the desktop. In Retro Mode's own session, picking one switches to Steam Game Mode, which starts the game (Proton, controller layouts and cloud saves as usual); when the game closes, you're back in Retro Mode. Each switch takes a few seconds. (Steam can't run inside Retro Mode itself: in a Gamescope session the Steam client takes over the screen and input, hiding ES-DE.) Installing and buying games is still done in Steam or Heroic.

**The HammerDeck theme:** ES-DE looks like the boot screen: dark stone, red neon panels, the HAMMERDECK lettering up top, the same metal lettering for Steam, PC Games and the HammerDeck menu, and its own neon clicks and buzzes. Retro Mode starts with HammerDeck's own start-up screen (the boot screen's neon emblem and HAMMERDECK OS, with a red progress bar) instead of RetroDECK's: RetroDECK copies its splash back on every start, so `es-splash` puts ours back in the half second before ES-DE shows it. Three layouts, picked in ES-DE under Main Menu → UI Settings → Theme Variant: **Game list with covers** (the default), **Game list with videos**, and **Cover grid**. For Steam games the faded background is the game's own Steam artwork. `es-sync` copies the theme into RetroDECK's theme folder each time Retro Mode starts and switches ES-DE to it once; if you pick another theme in UI Settings, that choice stays. The system logos, console pictures, system facts and the Exo 2 font are read at run time from ES-DE's Slate theme inside RetroDECK, so nothing of theirs is copied into HammerDeck. A system with no logo shows its name instead.

How the launch works: ES-DE runs inside the RetroDECK flatpak, so it starts `/usr/libexec/hammerdeck/es-launch` on the host with `flatpak-spawn --host`. That needs one extra flatpak permission for RetroDECK (`org.freedesktop.Flatpak`), which `es-sync` adds as a per-user override in `~/.local/share/flatpak/overrides/`. Its systems are in a marked block of `~/retrodeck/ES-DE/custom_systems/es_systems.xml`, and anything you add outside that block is kept. Log: `~/.local/state/hammerdeck/es-launch.log`.

**First time:** if RetroDECK hasn't been set up yet, the Retro Mode entry opens RetroDECK's setup in the current desktop or Game Mode (its pop-ups need a mouse or touch) instead of switching. Choose **Internal Storage**, then open Retro Mode again.

**ROMs and BIOS:** each user gets `~/retrodeck/roms/<system>` (one folder per system ES-DE knows: `snes`, `gba`, `psx`, ...) and `~/retrodeck/bios` on first login, so games can be copied in before RetroDECK is ever opened. When RetroDECK's first-time setup asks where to store data, choose **Internal Storage**: it keeps these folders and everything in them. To use an SD card instead, choose SD Card and move the files over.

**Steam tiles:** HammerDeck adds its tiles (Retro Mode, RetroDECK, Install Windows Game), with artwork, the first time Steam has been running for a minute after login. They're added once; if you remove one from Steam, it stays removed. The artwork shows after the next Steam restart. To redo the setup, delete `~/.local/share/hammerdeck/user-setup.json` and log in again.

How it works: Retro Mode is a `gamescope-session-plus` client, the same runner Bazzite uses for Gamemode, so screen rotation, handheld quirks and resolution behave the same. The tile runs `steamosctl switch-to-desktop-mode hammerdeck-retro.desktop`, the same command Steam's "Switch to Desktop" uses with a different session. The Retro Mode artwork comes from `python3 branding/make_steam_art.py` (output in `build_files/branding/steam/`).

**12-hour clock.** ES-DE can only show 24-hour time (its time formatter has no 12-hour hour or AM/PM, whatever the theme asks for), so in Retro Mode `retro-clock` draws the clock instead: 1:45 PM, in the top-left corner where ES-DE puts its own, in ES-DE's font, over any theme. ES-DE's own clock is turned off while Retro Mode is open and back on when it closes. It hides while a game is being played and, on the desktop, while another window is in front. Turning "Display clock" on in ES-DE's menu during Retro Mode brings back ES-DE's 24-hour one instead.
**No controller? The keyboard works.** RetroDECK sets its emulators up for a controller, so on a laptop with none connected the PS2, PS3, Xbox and 3DS games didn't respond to the keyboard. Now, while Retro Mode runs, `retro-input` checks every few seconds: with no controller, those emulators use the keyboard; plug in or pair one and they go back to the controller setup they had, with player 1 set to the controller that's connected, whichever make it is (switching happens when the emulator isn't open, so plug the controller in before starting a game). ES-DE's menus and the RetroArch systems (NES, SNES, GBA, N64, DS, Genesis, ...) already work with both. The prompt bar at the bottom of ES-DE follows along too: keyboard keys (ENTER, BKSP, ESC, arrows...) with no controller, the usual Xbox buttons with one. It's picked as Retro Mode opens, so plug the controller in first. (The keycaps are drawn by `python3 branding/make_key_icons.py`; the theme loads `help-icons.xml`, which `retro-input` makes a copy of `help-keyboard.xml` or `help-controller.xml`.)

| System | Keyboard |
|---|---|
| PS2 (always works next to the controller) | Arrows = D-pad, W A S D = left stick, I J K L = △ □ ✕ ○, Enter = Start, Backspace = Select, Q / E = L1 / R1, 1 / 3 = L2 / R2 |
| PS3 | Arrows = D-pad, W A S D = left stick, Z X C V = □ ✕ ○ △, Enter = Start, Space = Select, Q / E = L1 / R1, R / T = L2 / R2, Backspace = PS button |
| 3DS | Arrows = circle pad, T F G H = D-pad, A S Z X = A B Y X, M = Start, N = Select, Q / W = L / R |
| Xbox | xemu's own keyboard layout |
| Everything else (RetroArch) | Arrows, X / Z = A / B, S / A = X / Y, Q / W = L / R, Enter = Start, Right Shift = Select, M = menu |

`retro-input status` shows what's connected and which controls each emulator has; the first original of each settings file is kept in `~/.local/state/hammerdeck/retro-input/original/`.

**Background scraper (game art without the waiting):** ES-DE's own scraper takes over the whole screen until it's done. HammerDeck has its own that works in the background, like Batocera's: a small box in the top-right corner shows the system, the game and a progress bar on top of ES-DE, and you keep browsing and playing (the box hides while a game is being played). On the desktop the box only appears while ES-DE is open; otherwise the progress shows in the system tray's pop-up (with Pause and Cancel), so nothing sits over your windows. It never takes the mouse, keyboard or controller.

- **Starts by itself:** 10 minutes after login and every 3 hours it looks for games that have no cover or screenshot yet (new ROMs, for example) and scrapes just those. Or start it now: **Scrape Game Art** in the app menu, or in Retro Mode's HammerDeck menu.
- **Pause / stop:** on the desktop, the scraper also shows in the system tray's progress (Pause and Cancel buttons); the app-menu entry has Pause, Carry On and Stop (right-click). Stopped by you, it waits until the next day before starting by itself again.
- **Uses your ScreenScraper account from ES-DE** (Main menu → Scraper → Account settings: sign in once there). It's read when the scraper runs; nothing else stores it.
- **What it gets:** name, description, release date, developer, publisher, genre, players and rating, plus cover, screenshot, logo (ES-DE's "marquee") and video, about 5 ScreenScraper requests per game. ScreenScraper allows 20,000 a day for a free account; when that's used up, the box says so and it carries on the next day by itself.
- **Never overwrites:** pictures ES-DE already has are kept, and details are only filled in where a game has none (your names, favourites and play counts stay). New pictures show in ES-DE straight away; new details are written to ES-DE's game lists when ES-DE isn't running, and ES-DE shows them the next time it starts.
- Games ScreenScraper doesn't know are skipped for 30 days.
- **One game at a time:** in a game list, stop on the game and **hold Select** (the small left button) to open its edit screen, then press Y to scrape it, or change any line by hand. A quick press of Select opens the list options as usual, with **Edit this game's metadata** as the last line; that's also the way with controllers the shortcut doesn't work on, such as PlayStation ones (`retro-edit`). Pick the right match, then Save. This is ES-DE's own scraper; once you've saved a ScreenScraper account, `es-sync` sets it (once) to use that account, prefer USA art and fetch every art type.

How it works: `scraper run` (the user service `hammerdeck-scraper.service`, started by `hammerdeck-scraper.timer`) finds games with no art in `downloaded_media`, has [Skyscraper](https://github.com/Gemba/skyscraper) (built into the image by the `Containerfile`) fetch them from ScreenScraper, generates ES-DE files into a temporary folder and moves the pictures into ES-DE's folders, then clears Skyscraper's own copies so videos don't take the space twice. Progress is in `~/.local/state/hammerdeck/scraper.json`, the log in `~/.local/share/hammerdeck/scraper/last-run.log`. `scraper-overlay` draws the box: a layer-shell window on the KDE desktop (started from `/etc/xdg/autostart`), and a Gamescope overlay window (`GAMESCOPE_EXTERNAL_OVERLAY`) in Retro Mode (started by `retro-session.sh`).

## Windows games

**Double-click a Windows game's setup `.exe` (or `.msi`) in the desktop**, or pick the **Install Windows Game** tile in Steam and choose the file (it opens in `~/Downloads`). HammerDeck asks what to do:

| Choice | What happens |
|---|---|
| **Install it** | For setup programs. Asks the game's name (it reads it from the installer when it can), makes a Proton setup just for this game, runs the installer, finds the game's `.exe` and adds the game to Steam with artwork |
| **Add it to Steam as it is** | For games that are already unpacked: the `.exe` you opened *is* the game |
| **Just run it once** | Runs it with Proton without adding anything to Steam |

Tips:
- **Keep the installer's suggested install folder.** HammerDeck looks for the game inside its own Proton setup.
- **The first install takes a few extra minutes**, because Proton (GE-Proton) and its runtime are downloaded once (about 1 GB).
- If HammerDeck can't tell which program is the game (for example, the installer made no shortcuts), it shows a list with its best guess on top.

**Where things go:** each game gets `~/Games/HammerDeck/<Game>/`:

| Path | What it is |
|---|---|
| `prefix/` | The game's own Windows setup (Proton prefix). The game is installed in `prefix/drive_c/` |
| `launch.sh` | What Steam runs. It starts the game with the GE-Proton version it was installed with, so a Proton update can't break a working game. To try another Proton, set `PROTONPATH` at the top |
| `art/` | The artwork |
| `install.log` | Proton's output, for troubleshooting |

The game also appears in the desktop app menu (`~/.local/share/applications/hammerdeck-game-*.desktop`). **To uninstall**, remove the game from Steam and delete its folder in `~/Games/HammerDeck/`.

**Artwork:** by default HammerDeck draws its own: the game's icon (taken from its `.exe`) and its name in HammerDeck's red-and-chrome style. For real cover art, get a free API key at [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) and save it in `~/.config/hammerdeck/steamgriddb.key`. HammerDeck then downloads the game's cover, banner, header and logo from SteamGridDB (it sends the game's name to look them up). You can also change any game's art later with SGDBoop.

How it works: games run with `umu-run` (the launcher Heroic and Faugus use for Proton outside Steam) and are added with Steam's own add-non-Steam-game command (`steamos-add-to-steam`). The game's `.exe` is found from the Start-menu and desktop shortcuts the installer creates, ignoring uninstallers and redistributables. If there are none, HammerDeck checks every new `.exe`. Double-clicking `.exe`/`.msi` files is set up in `/etc/xdg/mimeapps.list` (section 3b of `build.sh`). Protontricks and Faugus are still under right-click → Open With.

## Boot mode and speed

HammerDeck starts on the KDE desktop, and Steam doesn't start with it, which gets you to a usable screen sooner. To change either, open the app menu:

| Menu entry | What it does |
|---|---|
| **Boot to Game Mode** | Starts in Steam Gamemode from the next boot (Bazzite's `ujust set-default-game-mode`) |
| **Boot to Desktop** | Starts on the desktop from the next boot |
| **Boot to Retro Mode** | Starts in Retro Mode (ES-DE with emulators and the Steam library, Batocera-style) from the next boot |
| **Steam at Startup (on/off)** | Steam starts in the background with the desktop, or not |

The same from a terminal: `/usr/libexec/hammerdeck/boot-mode game|desktop|retro|steam on|steam off|status`. While Retro Mode is the start-up choice, Game Mode's "Switch to Desktop" also opens Retro Mode (it's set as the desktop session); the KDE desktop is under HammerDeck → Desktop in ES-DE, and Boot to Desktop or Boot to Game Mode puts things back. Machines that were already on Gamemode switch to the desktop once, at the first login after the update (`user-setup`); after that, your choice stays.

Boot speed fixes (section 3a of `build.sh`, each measured with `systemd-analyze`):

| Fix | Saves |
|---|---|
| `systemd-nsresourced` off. It took ~6 s loading BPF programs at every boot, and DNS (and everything after it) waited for it. Only unprivileged systemd containers use it; podman, distrobox and Flatpak don't. `sudo systemctl enable --now systemd-nsresourced.socket` turns it back on | ~6 s |
| Greenboot's health check no longer waits for the network (its DNS check is off in Bazzite anyway) | ~3 s |
| Bazzite's IWD migration runs once instead of every boot | ~1 s |
| Bundled-app installer runs two minutes after boot instead of during it | no network wait |
| Boot screen is 1.5 MB instead of 85 MB of frames, so the boot loader reads a smaller boot image | ~2 s |
| AMD "seamless boot" (`amdgpu.seamless=1`, AMD/Intel image only, `/usr/lib/bootc/kargs.d/`): the boot screen stays up while the graphics driver takes over, instead of going black for ~2 s | no black gap |
| GRUB menu hidden (`boot-menu.sh`). This system's GRUB uses bootupd's fixed `grub.cfg`, which ignores Fedora's `menu_auto_hide` and showed the menu every time; `boot-menu.sh` writes `/boot/grub2/user.cfg`, which that `grub.cfg` reads, so the menu stays hidden after a good boot and shows for 5 s after a failed one. To see it once: `sudo grub2-editenv - set menu_show_once_timeout=10` | ~2 s, no menu |
| Smaller boot image (AMD/Intel image): server storage cards, network and cluster filesystems, Wi-Fi, Intel and old-AMD graphics, LVM/RAID, FIPS and smart-card unlocking are left out of it (all still on the system). GRUB reads it at ~30 MB/s, and at 158 MB "Booting HammerDeck" stayed on screen ~5 s | ~2–3 s |

Not fixable in software: the Dell firmware's own ~8 s. In the BIOS setup (F2 at power-on), setting **Fastboot** to **Minimal** usually saves a few seconds.

## Day-to-day changes

- **Add or remove an app:** edit `flatpaks.list` and push. Machines install new apps two minutes after their next boot after updating.
- **Add a system package:** add it to the `dnf5 install` line in `build.sh`.
- **Updates:** see Updates below. The image also rebuilds daily, picking up Bazzite's and Fedora's fixes.

### Game Options (Retro Mode)

Batocera-style options per console, in Retro Mode's **HammerDeck** menu (**Game Options**) or the
app menu. Works with a controller: pick a console, then ◀ ▶ to change. Changes apply the next
time a game starts.

| Option | Consoles |
|---|---|
| Picture: Original, Stretch, or Widescreen (a real 16:9 hack) | Widescreen: N64, PlayStation, Dreamcast, PS2, GameCube/Wii, Genesis. Nintendo DS (screens side by side). Stretch: most others, arcade included |
| Detail: Original or HD (about 1080 lines) | N64, PlayStation, Dreamcast, PS2, Nintendo DS |
| Borders beside 4:3 games | SNES, N64, Genesis, Master System, PlayStation |
| Look: Sharp pixels, Smooth, CRT scanlines | All RetroArch consoles |
| Rewind, Resume where you left off | Most RetroArch consoles |
| Swap A/B buttons (Nintendo layout) | NES, SNES, N64, Game Boy family |

Genesis widescreen switches to the Genesis Plus GX Wide emulator, from the next Retro Mode start.
From a terminal: `/usr/libexec/hammerdeck/game-options list` and `... set snes look crt`.
To delete a game from the game menu: highlight it, Select → Edit this game's metadata → Delete.

## Updates

**HammerDeck Update** (in the app menu, under System) is the one-click updater:

- It shows the installed version and checks GitHub for a newer HammerDeck. If there is one, it lists **what's new** (the changes pushed to this repo since the installed version was built) and offers **Update Now**.
- **Update Now** downloads the new HammerDeck and updates the apps (Flatpaks), with a progress bar. No password, no terminal. You can keep using the computer.
- When it's done: **Restart Now**. The new version starts after the restart.
- **Notifications:** every 6 hours (and 15 minutes after start-up) it checks by itself; when there's a new update you get a notification with an **Update Now** button, once per update. After an update is installed, one more reminds you to restart.
- **In Game Mode**, Steam → Settings → System → Check for updates does the same (Bazzite's Steam updater, also uupd).
- **Safe:** the update is installed next to the running system, not over it. If a new version has a problem, pick the previous one in the boot menu (hold Shift or press Esc at power-on, or it shows by itself after a failed start).

From a terminal, `sudo bootc upgrade && systemctl reboot` still works too.

How it works: the window (`hammerdeck-update`, GTK 4/libadwaita) starts `hammerdeck-update-check.service` or `hammerdeck-update.service`, which run `/usr/libexec/hammerdeck/system-update check|apply` as root. A polkit rule (`/usr/share/polkit-1/rules.d/hammerdeck-update.rules`) lets the person at the computer start just those two services without a password. `check` uses `bootc upgrade --check`; `apply` runs `uupd`, the same updater Bazzite uses, and both write their progress to `/run/hammerdeck-update/state.json`, which the window shows and `hammerdeck-update-notify` (a user service watching that file) turns into notifications. Bazzite's own "Bazzite Updater" app is hidden from the menu, since it does the same job.

---

## Roadmap

- [x] **Phase 1:** custom image, bundled apps, Retro Mode session (experimental). Tested in a VMware VM: the switch, app install and session file all work.
- [x] AMD/Intel and NVIDIA versions
- [ ] **Phase 2:** polish Retro Mode.
  - [x] Run it through Bazzite's Gamemode session runner; quitting ES-DE goes to the desktop
  - [x] "Retro Mode" and "RetroDECK" tiles in Steam, with artwork
  - [x] Create ROM/BIOS folders ahead of time
  - [x] Boot straight into Retro Mode (Boot to Retro Mode)
  - [x] Steam and PC games in ES-DE, with Steam's artwork; Game Mode / Desktop / Restart / Power Off menu
  - [ ] Test on real hardware
  - [x] HammerDeck theme for ES-DE
- [ ] **Phase 3:** **one-click Windows installer.**
  - [x] Double-click a `setup.exe` or `.msi` → it creates a Proton prefix, runs the installer, finds the game's exe, and adds it to Steam with artwork
  - [x] "Install Windows Game" tile for Gamemode; portable games; optional SteamGridDB art
  - [ ] Test with real game installers (GOG, itch.io, and the like) on hardware
- [x] **Phase 4:** branding: name, logo, wallpaper, boot splash, Steam boot/sleep videos, terminal banner
- [x] **Phase 5:** standalone: HammerDeck installer ISO (USB stick) and the HammerDeck Update app
  - [ ] Test the installer ISO on real hardware (the ISO is made like Bazzite's: live desktop + Anaconda, with Titanoboa)
- [x] Background game-art scraper with a corner progress box (Batocera-style)
  - [ ] Check the progress box inside the Retro Mode session (Gamescope)

## Known limits

- Online games with kernel anti-cheat that block Linux won't run. No OS can fix that.
- Older NVIDIA cards (pre-GTX 16 series) have weak support on Bazzite.
- Retro Mode hasn't been fully tested on real hardware yet.

Built from the [Universal Blue image template](https://github.com/ublue-os/image-template).
