#!/usr/bin/env python3
"""Assembles the Lingmo and Lingmo-dark icon themes.

    python3 assemble.py --src REPO --generated GEN_DIR --out DIR

The base is LingmoOS's own icon theme (lingmo-light, in src/ and links/ of this
repository, synced from upstream with lingmo-theme/sync-upstream.sh).  On top of it:

  * our app names that upstream draws under another name become aliases
    (APP_ALIASES: lingmo-terminal -> utilities-terminal, ...);
  * our apps upstream has no icon for get the icons drawn by generate.py
    (GEN_DIR/icons/Lingmo/apps/{scalable,22}); upstream always wins;
  * Lingmo-dark: the same tree, with the monochrome icons (actions, */symbolic,
    places and devices at 16-24 px) turned from dark grey to white, as the old
    Crule-dark did, plus upstream's dark/ overrides; everything else is a
    relative link into Lingmo;
  * Crule and Crule-dark: empty themes that inherit Lingmo / Lingmo-dark, so a
    session that still names the old theme keeps getting icons.

writes DIR/Lingmo, DIR/Lingmo-dark, DIR/Crule, DIR/Crule-dark.
"""
import argparse
import colorsys
import os
import re
import runpy
import shutil
import sys

CONTEXT_DIRS = ["actions", "animations", "apps", "categories", "devices", "emblems",
                "mimes", "mimetypes", "places", "status"]

# our launcher names -> the upstream icon that shows the same app
APP_ALIASES = {
    "lingmo-terminal": "utilities-terminal",
    "lingmo-texteditor": "accessories-text-editor",
    "lingmo-clock": "org.gnome.clocks",
    "lingmo-camera": "accessories-camera",
    "lingmo-photos": "org.gnome.photos",
    "lingmo-mail": "internet-mail",
    "lingmo-reader": "accessories-ebook-reader",
    "lingmo-notes": "accessories-notes",
    "lingmo-help": "help-browser",
    "lingmo-updater": "lingmo-updator",
    "lingmo-spotlight": "search",
    "lingmo-imagewriter": "imagewriter",
    "lingmo-studio": "kdenlive",
    "lingmo-screenlocker": "lock-screen",
    "lingmo-shutdown": "shutdown",
    "lingmo-power": "gnome-power-manager",
    "lingmo-notifications": "lingmo-notification",
    "lingmo-widgets": "cs-applets",
    "lingmo-optimizer": "stacer",
    "lingmo-store": "lingmo-appstore",
}

DARK_TEXT = "#ffffff"
# colours in a monochrome icon: stylesheet "color:", fill/stroke attributes and styles
COLOR_RE = re.compile(r"((?:color|fill|stroke)\s*[:=]\s*\"?)(#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b)")


def mono_dir(ctx, size):
    """Directories whose icons are drawn in one ink colour (recoloured for dark)."""
    return ctx == "actions" or size == "symbolic" or (ctx in ("places", "devices") and size in ("16", "22", "24"))

INHERITS = "Lingmo-generated,WhiteSur-light,breeze,hicolor"
INHERITS_DARK = "Lingmo-generated,WhiteSur-dark,breeze-dark,hicolor"


def copy_tree(src, dst):
    """Merge src into dst; symlinks stay symlinks, later trees win."""
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out = os.path.normpath(os.path.join(dst, rel))
        os.makedirs(out, exist_ok=True)
        for name in files + [d for d in dirs if os.path.islink(os.path.join(root, d))]:
            if name == ".directory":
                continue
            s, d = os.path.join(root, name), os.path.join(out, name)
            if os.path.lexists(d):
                shutil.rmtree(d) if os.path.isdir(d) and not os.path.islink(d) else os.remove(d)
            if os.path.islink(s):
                os.symlink(os.readlink(s), d)
            else:
                shutil.copy2(s, d)


def link(target, path):
    if os.path.lexists(path):
        os.remove(path)
    os.symlink(target, path)


def find_icon(dir_, name):
    for ext in (".svg", ".png"):
        if os.path.lexists(os.path.join(dir_, name + ext)):
            return name + ext
    return None


def index_theme(src_index, name, comment, inherits, example=None):
    text = open(src_index, encoding="utf-8").read()
    text = re.sub(r"(?m)^Name=.*$", "Name=" + name, text, count=1)
    text = re.sub(r"(?m)^Comment=.*$", "Comment=" + comment, text, count=1)
    text = re.sub(r"(?m)^Inherits=.*$", "Inherits=" + inherits, text, count=1)
    if example:
        text = re.sub(r"(?m)^Example=.*$", "Example=" + example, text, count=1)
    return text


def scaled_links(theme):
    for d in CONTEXT_DIRS:
        for s in ("@2x", "@3x"):
            link(d, os.path.join(theme, d + s))


def is_dark_grey(color):
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return 0.1 < l < 0.5 and s < 0.15   # ink greys; black shadows stay


def dark_variant(text):
    """The icon for dark backgrounds, or None if it reads on both."""
    changed = [False]

    def sub(m):
        if is_dark_grey(m.group(2)):
            changed[0] = True
            return m.group(1) + DARK_TEXT
        return m.group(0)

    new = COLOR_RE.sub(sub, text)
    return new if changed[0] else None


def build_dark(light, dark, overrides):
    """Lingmo-dark: links into Lingmo, real files only where the dark icon differs."""
    os.makedirs(dark, exist_ok=True)
    recoloured = 0
    for ctx in CONTEXT_DIRS:
        base = os.path.join(light, ctx)
        for size in sorted(os.listdir(base)):
            sdir = os.path.join(base, size)
            if os.path.islink(sdir) or not os.path.isdir(sdir):
                continue
            changes = {}
            for f in os.listdir(sdir) if mono_dir(ctx, size) else []:
                p = os.path.join(sdir, f)
                if os.path.islink(p) or not f.endswith(".svg"):
                    continue
                try:
                    text = open(p, encoding="utf-8").read()
                except UnicodeDecodeError:
                    continue
                new = dark_variant(text)
                if new is not None:
                    changes[f] = new
            for f, ov in overrides.items():
                if os.path.lexists(os.path.join(sdir, f)) and size == "scalable":
                    changes[f] = ov
            out = os.path.join(dark, ctx, size)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if not changes:   # nothing differs: the whole directory is Lingmo's
                link(os.path.join("..", "..", "Lingmo", ctx, size), out)
                continue
            os.makedirs(out, exist_ok=True)
            for f in os.listdir(sdir):
                p, q = os.path.join(sdir, f), os.path.join(out, f)
                if f in changes:
                    with open(q, "w", encoding="utf-8") as fh:
                        fh.write(changes[f])
                    recoloured += 1
                elif os.path.islink(p):   # aliases resolve inside the dark dir
                    link(os.readlink(p), q)
                else:
                    link(os.path.join("..", "..", "..", "Lingmo", ctx, size, f), q)
    scaled_links(dark)
    return recoloured


def compat_theme(path, name, inherits):
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "index.theme"), "w", encoding="utf-8") as f:
        f.write("[Icon Theme]\nName=%s\nComment=Old name of the Lingmo icon theme\nInherits=%s\n"
                "Hidden=true\nDirectories=\n" % (name, inherits))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True, help="repository root (src/, links/, dark/, tools/)")
    ap.add_argument("--generated", required=True, help="generate.py output directory")
    ap.add_argument("--out", required=True, help="output directory (share/icons)")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    light, dark = os.path.join(out, "Lingmo"), os.path.join(out, "Lingmo-dark")
    for t in (light, dark):
        if os.path.lexists(t):
            shutil.rmtree(t)

    for ctx in CONTEXT_DIRS:
        copy_tree(os.path.join(args.src, "src", ctx), os.path.join(light, ctx))
    for ctx in CONTEXT_DIRS:
        lsrc = os.path.join(args.src, "links", ctx)
        if os.path.isdir(lsrc):
            copy_tree(lsrc, os.path.join(light, ctx))
    restore = runpy.run_path(os.path.join(args.src, "tools", "restore-aliases.py"))["restore"]
    restored = restore(light)

    apps_scalable, apps_22 = os.path.join(light, "apps", "scalable"), os.path.join(light, "apps", "22")
    aliased = 0
    for ours, theirs in APP_ALIASES.items():
        if find_icon(apps_scalable, ours):
            continue   # upstream draws it under our name now
        for d in (apps_scalable, apps_22):
            t = find_icon(d, theirs)
            if t:
                link(t, os.path.join(d, ours + os.path.splitext(t)[1]))
                aliased += 1 if d == apps_scalable else 0
        if not find_icon(apps_scalable, ours):
            print("warning: no upstream icon %s for %s" % (theirs, ours), file=sys.stderr)

    gen_apps = os.path.join(args.generated, "icons", "Lingmo", "apps")
    filled = []
    for f in sorted(os.listdir(os.path.join(gen_apps, "scalable"))):
        name = os.path.splitext(f)[0]
        if find_icon(apps_scalable, name):
            continue   # upstream (or an alias) wins
        shutil.copy2(os.path.join(gen_apps, "scalable", f), os.path.join(apps_scalable, f))
        small = os.path.join(gen_apps, "22", name + ".png")
        if os.path.exists(small) and not find_icon(apps_22, name):
            shutil.copy2(small, os.path.join(apps_22, name + ".png"))
        filled.append(name)

    src_index = os.path.join(args.src, "src", "index.theme")
    with open(os.path.join(light, "index.theme"), "w", encoding="utf-8") as f:
        f.write(index_theme(src_index, "Lingmo", "Lingmo OS icon theme (light)", INHERITS, "folder"))
    scaled_links(light)

    overrides = {}
    ddir = os.path.join(args.src, "dark")
    for f in os.listdir(ddir) if os.path.isdir(ddir) else []:
        if f.endswith(".svg"):
            overrides[f] = open(os.path.join(ddir, f), encoding="utf-8").read()
    recoloured = build_dark(light, dark, overrides)
    with open(os.path.join(dark, "index.theme"), "w", encoding="utf-8") as f:
        f.write(index_theme(src_index, "Lingmo-dark", "Lingmo OS icon theme (dark)", INHERITS_DARK, "folder"))

    compat_theme(os.path.join(out, "Crule"), "Crule", "Lingmo")
    compat_theme(os.path.join(out, "Crule-dark"), "Crule-dark", "Lingmo-dark")

    broken = [os.path.relpath(os.path.join(r, n), out) for t in (light, dark)
              for r, ds, fs in os.walk(t) for n in fs + ds
              if os.path.islink(os.path.join(r, n)) and not os.path.exists(os.path.join(r, n))]
    if broken:
        sys.exit("broken links: " + ", ".join(broken[:20]))
    print("Lingmo: %d aliases restored, %d app aliases, %d drawn by us (%s); Lingmo-dark: %d recoloured"
          % (restored, aliased, len(filled), " ".join(filled), recoloured))


if __name__ == "__main__":
    main()
