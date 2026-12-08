"""Game details (description, developer, genre, release date, ...) from Steam's own
files on this machine, for ES-DE's game lists. Nothing is downloaded.

  appcache/appinfo.vdf                       Steam's app database (binary): genres,
                                             release date, developers, publishers,
                                             review score, single/multi-player
  userdata/<user>/config/librarycache/<id>.json   the store description, cached when
                                             the game was viewed in the Steam library

details(appids) -> {appid: {"desc", "developer", "publisher", "genre", "releasedate",
                            "rating", "players"}}  (only the fields Steam has)
"""
import glob
import json
import os
import re
import struct
import time

STEAM = os.path.expanduser("~/.local/share/Steam")
APPINFO = os.path.join(STEAM, "appcache/appinfo.vdf")

GENRES = {  # Steam's genre ids
    "1": "Action", "2": "Strategy", "3": "RPG", "4": "Casual", "9": "Racing",
    "18": "Sports", "23": "Indie", "25": "Adventure", "28": "Simulation",
    "29": "Massively Multiplayer", "37": "Free to Play", "70": "Early Access",
}
SINGLE = {"2"}
MULTI = {"1", "9", "24", "27", "36", "37", "38", "39", "47", "48", "49"}


# ------------------------------------------------------------------ appinfo.vdf
def read_appinfo(want, path=APPINFO):
    """{appid: appinfo dict} for the wanted appids (ints). Versions 28 and 29."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return {}
    magic, = struct.unpack_from("<I", data, 0)
    off = 8
    strings = None
    if magic == 0x07564429:          # v29: key names are in a table at the end
        tbl, = struct.unpack_from("<q", data, off)
        off += 8
        n, = struct.unpack_from("<I", data, tbl)
        p, strings = tbl + 4, []
        for _ in range(n):
            e = data.index(b"\0", p)
            strings.append(data[p:e].decode("utf-8", "replace"))
            p = e + 1
    elif magic != 0x07564428:
        return {}

    def cstr(p):
        e = data.index(b"\0", p)
        return data[p:e].decode("utf-8", "replace"), e + 1

    def kv(p):
        d = {}
        while True:
            t = data[p]
            p += 1
            if t == 8:
                return d, p
            if strings is not None:
                i, = struct.unpack_from("<I", data, p)
                k, p = strings[i], p + 4
            else:
                k, p = cstr(p)
            if t == 0:
                v, p = kv(p)
            elif t == 1:
                v, p = cstr(p)
            elif t in (2, 3):
                v, = struct.unpack_from("<i" if t == 2 else "<f", data, p)
                p += 4
            elif t in (7, 10):
                v, = struct.unpack_from("<Q" if t == 7 else "<q", data, p)
                p += 8
            else:
                raise ValueError(f"appinfo: value type {t}")
            d[k] = v

    out = {}
    try:
        while len(out) < len(want):
            appid, size = struct.unpack_from("<II", data, off)
            if appid == 0:
                break
            if appid in want:
                # info state, last change, token, sha1, change number, binary sha1
                d, _ = kv(off + 8 + 4 + 4 + 8 + 20 + 4 + 20)
                out[appid] = d.get("appinfo", d)
            off += 8 + size
    except (struct.error, ValueError, IndexError):
        pass  # a format Steam changed: use what was read
    return out


# ------------------------------------------------------------------ descriptions
def clean_bbcode(s):
    """Steam store text (BBCode with pictures) -> plain text."""
    s = re.sub(r"\[(img|imgvid|video|previewyoutube)\b[^\]]*\].*?\[/\1\]", "", s, flags=re.S | re.I)
    s = re.sub(r"\[(img|imgvid|video|previewyoutube)\b[^\]]*\]", "", s, flags=re.I)
    s = re.sub(r"\[\*\]\s*", "\n• ", s)
    s = re.sub(r"\[/?(p|br|h\d|list|olist|hr|table|tr|quote)\b[^\]]*\]", "\n", s, flags=re.I)
    s = re.sub(r"\[/?[a-z]+[^\]]*\]", "", s, flags=re.I)
    s = re.sub(r"https?://\S+", "", s)
    s = s.replace("\r", "")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"\n+•", "\n•", s)
    return s.strip()


def description(appid):
    for f in glob.glob(os.path.join(STEAM, "userdata/*/config/librarycache", f"{appid}.json")):
        try:
            with open(f) as fh:
                sections = dict(json.load(fh))
        except (OSError, ValueError, TypeError):
            continue
        d = (sections.get("descriptions") or {}).get("data") or {}
        for key in ("strFullDescription", "strSnippet"):
            text = clean_bbcode(d.get(key) or "")
            if len(text) > 40:
                return text
    return ""


# ------------------------------------------------------------------ together
def details(appids):
    info = read_appinfo({int(a) for a in appids})
    out = {}
    for appid in appids:
        c = (info.get(int(appid)) or {}).get("common") or {}
        d = {}
        desc = description(appid)
        if desc:
            d["desc"] = desc
        assoc = list((c.get("associations") or {}).values())
        for kind in ("developer", "publisher"):
            names = [a.get("name") for a in assoc if a.get("type") == kind and a.get("name")]
            if names:
                d[kind] = ", ".join(names[:2])
        g = [str(x) for x in (c.get("genres") or {}).values()]
        prim = str(c.get("primary_genre", ""))
        if prim in g:
            g.remove(prim)
            g.insert(0, prim)
        g = [GENRES[x] for x in g if x in GENRES]
        if g:
            d["genre"] = ", ".join(g[:2])
        rel = c.get("original_release_date") or c.get("steam_release_date")
        try:
            if int(rel) > 0:
                d["releasedate"] = time.strftime("%Y%m%dT000000", time.gmtime(int(rel)))
        except (TypeError, ValueError):
            pass
        try:
            pct = int(c.get("review_percentage") or 0)
            if pct > 0:
                d["rating"] = f"{pct / 100:.2f}"
        except (TypeError, ValueError):
            pass
        cats = {k.split("_")[-1] for k, v in (c.get("category") or {}).items() if v}
        if cats & MULTI:
            d["players"] = "1+" if cats & SINGLE else "2+"
        elif cats & SINGLE:
            d["players"] = "1"
        out[appid] = d
    return out
