# HammerDeck installer (live USB)

Builds the live system that `.github/workflows/build-disk.yml` turns into the
HammerDeck installer ISO with [Titanoboa](https://github.com/ublue-os/titanoboa).

- The live desktop is Bazzite's desktop image (`ghcr.io/ublue-os/bazzite:stable`),
  as on Bazzite's own ISOs. A welcome window offers **Install HammerDeck**.
- The installer is Anaconda. It installs the HammerDeck image that's stored on the
  stick (`--source-imgref=containers-storage:...`) and points the installed system
  at `ghcr.io/<owner>/hammerdeck[-nvidia]:latest` for updates.
- HammerDeck's bundled apps (`system_files/usr/share/hammerdeck/flatpaks.list`,
  copied here by the workflow) are on the stick too and copied to the new system.
- Secure Boot: like Bazzite, the installer queues Universal Blue's kernel signing key
  for enrolment. After installing, the first start shows a blue "MOK management"
  screen: choose Enroll MOK, Continue, Yes, and type the password `universalblue`.
  (Or turn Secure Boot off in the firmware settings.)

## Credit

Adapted from Bazzite's `installer/` (https://github.com/ublue-os/bazzite, commit
0d6a140764e0d98fb3cb90c488b853ae5b6d04c2), Apache License 2.0. HammerDeck changes:
names and labels (HammerDeck instead of Bazzite), HammerDeck artwork (boot-screen
logo, live-desktop wallpaper, installer icon, header logo and red colours; copied
from build_files/branding by the workflow), finding the HammerDeck image,
HammerDeck's apps added to the stick, and Bazzite's NVIDIA download helper left out.
