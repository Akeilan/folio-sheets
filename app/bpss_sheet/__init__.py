"""Spreadsheet (bpss-sheet)."""
import os
import shutil

VERSION = "0.25.0"
APP_NAME = "Spreadsheet"
APP_ID = "org.bpss.Sheet"


def _share():
    env = os.environ.get("BPSS_SHEET_SHARE")
    if env:
        return env
    tree = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "packaging", "root", "usr", "share")
    if os.environ.get("BPSS_ROOT"):          # Windows: beside the program
        return os.path.join(os.environ["BPSS_ROOT"], "share", "bpss-sheet")
    for d in ("/usr/share/bpss-sheet", os.path.join(tree, "bpss-sheet")):
        if os.path.isdir(d):
            return d
    return "/usr/share/bpss-sheet"


SHARE = _share()
CONFIG_NAME = "bpss-sheet"
DESKTOP_ID = APP_ID + ".desktop"
# this app's folders and desktop ids before the BPSS rename (0.25), newest first
OLD_NAMES = ("folio-sheet", "folio-sheets")
OLD_DESKTOP_IDS = ("org.folio.Sheet.desktop", "org.folio.Sheets.desktop")
_migrated = False


def config_dir():
    """~/.config/bpss-sheet. The first start under this name copies the settings, recent files,
    custom dictionary and themes from the old folder, and the AutoRecover copies from the old data
    folder; the old folders are kept as they were. File-type defaults made for the old name move
    to this one."""
    global _migrated
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    new = os.path.join(base, CONFIG_NAME)
    if not _migrated:
        _migrated = True
        for root in (base, data):
            target = os.path.join(root, CONFIG_NAME)
            if os.path.exists(target):
                continue
            for name in OLD_NAMES:
                old = os.path.join(root, name)
                if os.path.isdir(old):
                    try:
                        shutil.copytree(old, target, symlinks=True)
                    except Exception:
                        pass
                    break
        for f in (os.path.join(base, "mimeapps.list"), os.path.join(data, "applications", "mimeapps.list")):
            move_defaults(f, OLD_DESKTOP_IDS, DESKTOP_ID)
    return new


def move_defaults(path, old_ids, new_id):
    """Point file-type defaults in a mimeapps.list at new_id instead of the old desktop ids."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return False
    if not any(o in text for o in old_ids):
        return False
    out = []
    for line in text.splitlines(True):
        key, eq, value = line.partition("=")
        if eq and not line.lstrip().startswith(("#", "[")):
            ids, seen = [], set()
            for i in value.strip().split(";"):
                i = new_id if i in old_ids else i
                if i and i not in seen:
                    seen.add(i)
                    ids.append(i)
            line = "%s=%s;\n" % (key, ";".join(ids)) if ids else ""
        out.append(line)
    try:
        with open(path + ".bpss-new", "w", encoding="utf-8") as fh:
            fh.write("".join(out))
        os.replace(path + ".bpss-new", path)
    except OSError:
        return False
    return True
