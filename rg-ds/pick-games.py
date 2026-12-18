#!/usr/bin/python3
"""Picks the games for the RG DS card from RetroDECK's ROMs on this PC.

One copy of each game: USA first, then World, untagged dumps, Europe, English
versions of Japan-only games, Japan; the newest revision; the plain release over
special editions. Left out: demos, kiosk / DS Download Station / broadcast
copies, Download Station and GBA videos, event distribution carts, protos, betas,
pirate and bad dumps, and multi-game packs (2-in-1, superpacks...) except
Nintendo's own.

    rg-ds/pick-games.py plan.json [systems...]     (default: nds gba gbc gb snes nes n64 megadrive=genesis)

A system can be card=pc when the folders' names differ (Batocera's megadrive is
RetroDECK's genesis).

Writes plan.json for sync-games and prints what it picked.
"""
import os, re, json, sys, collections
PC = os.path.expanduser("~/retrodeck/roms")
SKIP_EXT = {".txt", ".xml", ".ips", ".bps", ".ups", ".cfg", ".srm", ".sav", ".state"}
NOTGAME = r"\b(demo|sample|kiosk|trial|video|preview|promo)\b|distribution|glitch fix|ds broadcast|download station|nintendo channel|gameboy advance video|\bgba video\b|\(debug|beta|proto|prototype"
PACK = r"\b\d+\s*-?\s*in\s*-?\s*1\b|\b\d+\s+games?\s+in\s+(1|one)\b|\bgames? in one\b|\b\d+ in one\b|fun pack|game pack|double pack|combo pack|super ?pack|sports pack|smash pack|three-in-one|two-in-one"
NIN = (r"pok[eé]mon|mario|zelda|kirby|metroid|donkey kong|\bdk\b|yoshi|wario|fire emblem|advance wars|"
       r"star ?fox|f-zero|golden sun|earthbound|mother|animal crossing|nintendogs|brain age|picross|"
       r"tetris|excite|wave race|super smash|pikmin|custom robo|punch-out|kid icarus|ice climber|balloon fight|"
       r"game ?& ?watch|rhythm heaven|warioware|classic nes series|famicom mini|nintendo|puzzle league")
def title(f):
    t = os.path.splitext(f)[0].lower()
    t = re.sub(r"^\d{3,5}\s*-\s*", "", t)            # release-list numbers ("1015 - ...")
    t = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]", "", t)
    t = t.replace("&", " and ").replace("_", " ").replace("é", "e")
    t = re.sub(r"[:\-–,.!'’]", " ", t)
    t = re.sub(r"\b(the|version)\b", " ", t)
    return re.sub(r"\s+", "", t)                  # "fire red" = "firered"
def tags(f): return " ".join(re.findall(r"[\(\[]([^\)\]]*)[\)\]]", f)).lower()
def score(f):
    tg = tags(f); lf = f.lower()
    if re.search(r"\b(usa|na|us|u)\b", tg): s = 0
    elif "world" in tg: s = 1
    elif re.search(r"\b(europe|eu|e|australia|uk)\b", tg): s = 2
    elif re.search(r"\b(japan|jp|j)\b", tg):
        s = 2.5 if re.search(r"t[\-\s]?en\b|\ben\b|english", tg) else 3
    else: s = 1.5          # no tags at all: usually a plain good dump
    if re.search(NOTGAME, lf) or re.search(r"\[(b|h|o|f|a)\d*\]", lf) or re.search(r"\b(hack|pirate|unl|patched|exp)\b", tg): s += 10
    rev = re.search(r"\brev\s*(\d+|[a-z])\b", tg)
    r = -(int(rev.group(1)) if rev and rev.group(1).isdigit() else (1 if rev else 0))
    ntags = len(re.findall(r"[\(\[]", f))
    zipped = 1 if lf.endswith((".zip", ".7z")) else 0
    return (s, r, ntags, zipped, len(f), f)
plan, report, folders = {}, {}, {}
OUT = sys.argv[1] if len(sys.argv) > 1 else "plan.json"
for s in (sys.argv[2:] or ["nds", "gba", "gbc", "gb", "snes", "nes", "n64", "megadrive=genesis"]):
    s, _, pc = s.partition("=")
    if pc: folders[s] = pc
    d = os.path.join(PC, pc or s); groups = collections.defaultdict(list)
    if not os.path.isdir(d):
        continue
    for f in os.listdir(d):
        if not f.startswith(".") and os.path.isfile(os.path.join(d, f)) and os.path.splitext(f)[1].lower() not in SKIP_EXT:
            groups[title(f)].append(f)
    keep, gone = [], collections.Counter()
    for t, fs in groups.items():
        best = sorted(fs, key=score)[0]
        if score(best)[0] >= 10: gone["demo/video only"] += 1; continue
        if re.search(PACK, best.lower()) and not re.search(NIN, best.lower()): gone["multi-game pack"] += 1; continue
        keep.append(best)
    plan[s] = sorted(keep); report[s] = (len(groups), len(keep), dict(gone))
json.dump({"source": PC, "folders": folders, "systems": plan}, open(OUT, "w"), indent=1)
for s, (g, k, gone) in report.items(): print(f"{s}: {g} titles -> keep {k}; leave out {gone}")
