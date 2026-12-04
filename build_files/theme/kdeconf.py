#!/usr/bin/env python3
"""Small helper for editing KDE config files (KConfig INI format) during the image build.

  kdeconf.py set FILE GROUP KEY VALUE       set one key (creates file/group if needed)
  kdeconf.py colors FILE SCHEME.colors      replace FILE's colour groups ([Colors:*],
                                            [ColorEffects:*], [WM]) with the scheme's

GROUP may be nested, written like  "Colors:Header][Inactive"  (the text between the
outer brackets of the header line). Other groups and keys are kept exactly as they are.
"""
import os
import sys

COLOR_PREFIXES = ("[Colors:", "[ColorEffects:", "[WM]")


def read_groups(path):
    """Return a list of (header, [lines]). The first header may be None (lines before any group)."""
    groups = [(None, [])]
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for raw in fh.read().splitlines():
                line = raw.rstrip()
                if line.startswith("[") and line.endswith("]"):
                    groups.append((line, []))
                else:
                    groups[-1][1].append(line)
    return groups


def write_groups(path, groups):
    out = []
    for header, lines in groups:
        while lines and lines[-1] == "":
            lines = lines[:-1]
        if header is None and not lines:
            continue
        if header is not None:
            if out:
                out.append("")
            out.append(header)
        out.extend(lines)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


def cmd_set(path, group, key, value):
    header = f"[{group}]"
    groups = read_groups(path)
    for h, lines in groups:
        if h == header:
            for i, line in enumerate(lines):
                if line.split("=", 1)[0].split("[$", 1)[0] == key and "=" in line:
                    lines[i] = f"{key}={value}"
                    break
            else:
                while lines and lines[-1] == "":
                    lines.pop()
                lines.append(f"{key}={value}")
            break
    else:
        groups.append((header, [f"{key}={value}"]))
    write_groups(path, groups)


def cmd_colors(path, scheme):
    keep = [g for g in read_groups(path) if not (g[0] and g[0].startswith(COLOR_PREFIXES))]
    add = [g for g in read_groups(scheme) if g[0] and g[0].startswith(COLOR_PREFIXES)]
    write_groups(path, keep + add)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "set":
        cmd_set(*sys.argv[2:])
    elif len(sys.argv) == 4 and sys.argv[1] == "colors":
        cmd_colors(*sys.argv[2:])
    else:
        sys.exit(__doc__)
