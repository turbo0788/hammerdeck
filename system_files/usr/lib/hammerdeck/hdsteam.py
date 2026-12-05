"""HammerDeck helpers for adding non-Steam games to the Steam library.
Shared by /usr/libexec/hammerdeck/user-setup and windows-installer.

Games are added with steamos-add-to-steam (Steam's own steam://addnonsteamgame
command), never by writing shortcuts.vdf directly, so a running Steam can't
overwrite or lose them. Artwork goes in userdata/<id>/config/grid/.
"""
import os
import shutil
import struct
import subprocess
import time

STEAM = os.path.expanduser("~/.local/share/Steam")

# Steam's grid file suffixes: library portrait, wide banner, game page header, title logo
ART_KINDS = {"portrait": "p", "banner": "", "hero": "_hero", "logo": "_logo"}


def read_shortcuts(path):
    """Parses Steam's binary shortcuts.vdf into {AppName: appid}."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return {}
    pos = 0

    def cstr():
        nonlocal pos
        end = data.index(b"\x00", pos)
        s = data[pos:end].decode("utf-8", "replace")
        pos = end + 1
        return s

    def obj():
        nonlocal pos
        out = {}
        while pos < len(data):
            t = data[pos]
            pos += 1
            if t == 0x08:
                return out
            key = cstr()
            if t == 0x00:
                out[key] = obj()
            elif t == 0x01:
                out[key] = cstr()
            elif t == 0x02:
                out[key] = struct.unpack_from("<I", data, pos)[0]
                pos += 4
            else:
                raise ValueError(f"unknown VDF type {t}")
        return out

    try:
        root = obj()
    except (ValueError, IndexError, struct.error):
        return {}
    result = {}
    for entry in root.get("shortcuts", {}).values():
        if isinstance(entry, dict):
            name = entry.get("AppName") or entry.get("appname")
            if name:
                result[name] = entry.get("appid")
    return result


def steam_users():
    base = os.path.join(STEAM, "userdata")
    try:
        return [os.path.join(base, d) for d in os.listdir(base) if d.isdigit() and d != "0"]
    except OSError:
        return []


def find_shortcut(name):
    """Returns (userdir, appid) if any Steam user has a shortcut with this name."""
    for u in steam_users():
        found = read_shortcuts(os.path.join(u, "config", "shortcuts.vdf"))
        if name in found:
            return u, found[name]
    return None, None


def steam_uptime():
    """Seconds the Steam client has been running, or None if it isn't."""
    try:
        out = subprocess.run(["pgrep", "-x", "-o", "steam"], capture_output=True, text=True).stdout.split()
        if not out:
            return None
        with open(f"/proc/{out[0]}/stat") as f:
            start_ticks = int(f.read().rsplit(")", 1)[1].split()[19])
        with open("/proc/uptime") as f:
            uptime = float(f.read().split()[0])
        return uptime - start_ticks / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError):
        return None


def steam_ready(min_age=60):
    """Steam is running, has a logged-in user, and has been up for min_age seconds."""
    age = steam_uptime()
    return age is not None and age > min_age and bool(steam_users())


def ensure_steam(timeout=300):
    """Starts Steam if needed and waits until it can take new games. Returns True if ready."""
    if steam_uptime() is None:
        subprocess.Popen(["steam", "-silent"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    end = time.time() + timeout
    while time.time() < end:
        if steam_ready(min_age=20):
            return True
        time.sleep(3)
    return False


def add_art(userdir, appid, art, overwrite=False):
    """art: {"portrait"|"banner"|"hero"|"logo": png path}"""
    if appid is None:
        return
    grid = os.path.join(userdir, "config", "grid")
    os.makedirs(grid, exist_ok=True)
    for kind, src in art.items():
        if kind not in ART_KINDS or not src or not os.path.exists(src):
            continue
        dst = os.path.join(grid, f"{appid}{ART_KINDS[kind]}.png")
        if overwrite or not os.path.exists(dst):
            shutil.copyfile(src, dst)


def add_to_steam(desktop_file, name, art=None, wait=60):
    """Adds a .desktop launcher to Steam (Steam must be running) and applies artwork.
    The shortcut's name in Steam is the .desktop file's Name=, which must equal `name`.
    Returns (userdir, appid), or (None, None) if Steam didn't add it in time."""
    userdir, appid = find_shortcut(name)
    if not userdir:
        subprocess.run(["steamos-add-to-steam", desktop_file], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + wait
        while time.time() < end and not userdir:  # Steam saves shortcuts.vdf a moment later
            time.sleep(2)
            userdir, appid = find_shortcut(name)
    if userdir and art:
        add_art(userdir, appid, art)
    return userdir, appid
