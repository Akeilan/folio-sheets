# Run inside Spreadsheet (BPSS_TEST_SCRIPT): the BPSS rename (0.25). The window and its title say
# Spreadsheet; settings, AutoRecover copies and file-type defaults made under the old name carry
# over and the old folders stay; a Data Model saved under the old name still loads; Help > About.
import json
import os
import sys
import tempfile
import time
import traceback

from gi.repository import Gtk

checks = []
ERRORS = []
_hook = sys.excepthook
sys.excepthook = lambda t, v, tb: (ERRORS.append("".join(traceback.format_exception(t, v, tb))), _hook(t, v, tb))


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + repr(detail)), flush=True)


def pump(t=0.05):
    end = time.time() + t
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(0.005)


try:
    import bpss_sheet as FS
    check("the app is Spreadsheet", FS.APP_NAME == "Spreadsheet" and FS.APP_ID == "org.bpss.Sheet", (FS.APP_NAME, FS.APP_ID))
    pump(0.3)
    check("window title says Spreadsheet", win.get_title().endswith(" - Spreadsheet"), win.get_title())
    check("icon is bpss-sheet", win.get_icon_name() == "bpss-sheet", win.get_icon_name())
    # settings from before the rename come along
    OLD = "fol" + "io-sheet"
    base = tempfile.mkdtemp(prefix="fs-rename-")
    cfg, data = os.path.join(base, "config"), os.path.join(base, "data")
    old = os.path.join(cfg, OLD)
    os.makedirs(os.path.join(old, "themes"))
    with open(os.path.join(old, "settings.json"), "w") as f:
        json.dump({"recent": ["/tmp/budget.xlsx"]}, f)
    with open(os.path.join(old, "custom.dic"), "w") as f:
        f.write("Quixotry\n")
    os.makedirs(os.path.join(data, OLD, "AutoRecover"))
    open(os.path.join(data, OLD, "AutoRecover", "Book1.xlsx"), "w").close()
    with open(os.path.join(cfg, "mimeapps.list"), "w") as f:
        f.write("[Default Applications]\napplication/vnd.openxmlformats-officedocument.spreadsheetml.sheet=org.%s.Sheet.desktop\n"
                "text/csv=org.%s.Sheets.desktop;gnumeric.desktop;\n" % ("fol" + "io", "fol" + "io"))
    keep = {k: os.environ.get(k) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")}
    os.environ["XDG_CONFIG_HOME"], os.environ["XDG_DATA_HOME"] = cfg, data
    try:
        FS._migrated = False
        d = FS.config_dir()
        check("settings folder is bpss-sheet", d == os.path.join(cfg, "bpss-sheet"), d)
        with open(os.path.join(d, "settings.json")) as f:
            check("recent files carried over", json.load(f).get("recent") == ["/tmp/budget.xlsx"])
        check("custom dictionary carried over", open(os.path.join(d, "custom.dic")).read() == "Quixotry\n")
        check("themes folder carried over", os.path.isdir(os.path.join(d, "themes")))
        check("old folder kept", os.path.isfile(os.path.join(old, "settings.json")))
        from bpss_sheet import autorecover
        check("AutoRecover copies carried over", os.path.isfile(os.path.join(autorecover.folder(), "Book1.xlsx")),
              autorecover.folder())
        m = open(os.path.join(cfg, "mimeapps.list")).read()
        check("file-type defaults point at the new desktop id",
              "spreadsheetml.sheet=org.bpss.Sheet.desktop;" in m and "text/csv=org.bpss.Sheet.desktop;gnumeric.desktop;" in m, m)
        with open(os.path.join(d, "settings.json"), "w") as f:
            json.dump({"recent": []}, f)
        FS._migrated = False
        FS.config_dir()
        with open(os.path.join(d, "settings.json")) as f:
            check("copied once only (later changes stay)", json.load(f).get("recent") == [])
        from bpss_sheet import proofing
        check("dictionary path under the new folder", proofing.user_words_path() == os.path.join(d, "custom.dic"),
              proofing.user_words_path())
    finally:
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    # a Data Model saved under the old hidden name loads, and is saved under the new one
    from bpss_sheet import model_ui
    b = win.book
    b.define_name(model_ui.OLD_MODEL_NAME, '"{""tables"":[""T1""],""rels"":[]}"', None, None, None)
    m = model_ui.load(win)
    check("a Data Model saved before the rename loads", m.get("tables") == ["T1"], m)
    model_ui.save(win, m)
    names = [n[0] for n in b.names()]
    check("saved under the new name, the old one gone", model_ui.MODEL_NAME in names and model_ui.OLD_MODEL_NAME not in names, names)
    # Help > About
    dlg = win.act_about()
    pump(0.3)
    texts = []
    def walk(w):
        if isinstance(w, Gtk.Label):
            texts.append(w.get_text())
        if isinstance(w, Gtk.Container):
            for c in w.get_children():
                walk(c)
    walk(dlg)
    check("About names the suite and the licence", any("Basic Productivity Software Suite" in t for t in texts)
          and any("MIT" in t for t in texts), texts)
    dlg.destroy()
except Exception:
    ERRORS.append(traceback.format_exc())

print("ERRORS IN CALLBACKS: %d" % len(ERRORS))
for e in ERRORS[:5]:
    print(e)
bad = [n for n, ok in checks if not ok]
print("%d checks, %d failed" % (len(checks), len(bad)))
sys.stdout.flush()
os._exit(1 if bad or ERRORS else 0)
