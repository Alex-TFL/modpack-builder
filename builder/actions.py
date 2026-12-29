"""Requests from the page and the extension."""
import json
import re
import shutil
import time
from .config import CHANGES, LOCK, PACKICONS, PACKNOTES, ROOT, SKIP
from .configs import configs
from .exports import prism_export, server_export
from .history import diff, history, manage, state
from .importing import import_pack
from .packwiz import cf_search, cfadd, create, pw
from .store import describe, info, notes, packicons, packnotes


def extension(d):
    packs = [info(p.parent) for p in sorted(ROOT.glob("*/pack.toml"))]
    msg = ""
    if d.get("a") == "add":
        with LOCK:
            msg = action({"a": "cf", "pack": d.get("pack", ""), "text": d.get("url", "")})
        packs = [info(p.parent) for p in sorted(ROOT.glob("*/pack.toml"))]
    return {"msg": msg, "packs": [{"name": p["name"], "mc": p["mc"], "loader": p["loader"],
                                   "mods": [m["key"] for m in p["mods"]]} for p in packs]}


def action(d):
    name = d.get("pack", "")
    folder = ROOT / name
    if d["a"] not in CHANGES or name not in [p.parent.name for p in ROOT.glob("*/pack.toml")]:
        return perform(d)
    snap = ROOT / ".history" / name / str(time.time_ns())
    shutil.copytree(folder, snap / "files", ignore=SKIP)
    try:
        return perform(d)
    finally:
        if diff(state(snap / "files"), state(folder)):
            meta = {"time": time.strftime("%Y-%m-%d %H:%M"), "label": CHANGES[d["a"]], "comment": "", "working": False}
            (snap / "meta.json").write_text(json.dumps(meta))
        else:
            shutil.rmtree(snap)


def perform(d):
    a = d["a"]
    if a == "create":
        create(d["pack"], d["mc"], d["loader"], d.get("ver", "").strip())
        describe(d["pack"], d.get("desc", ""))
        return "Pack created."
    if a == "import":
        return import_pack(d)
    if d["pack"] not in [p.parent.name for p in ROOT.glob("*/pack.toml")]:
        raise RuntimeError("Choose or create a pack first.")
    folder, key = ROOT / d["pack"], d.get("key", "")
    if key and key not in [m["key"] for m in info(folder)["mods"]]:
        raise RuntimeError("That mod is not in this pack.")
    if a == "packnote":
        data = packnotes()
        data[d["pack"]] = d["text"]
        PACKNOTES.write_text(json.dumps(data), encoding="utf-8")
        return "Saved."
    if a == "icon":
        if not d["data"].startswith("data:image/png;base64,"):
            raise RuntimeError("That image could not be used.")
        data = packicons()
        data[d["pack"]] = d["data"]
        PACKICONS.write_text(json.dumps(data))
        return "Icon updated."
    if a in ("rename", "delete"):
        return manage(d, folder)
    if a in ("history", "mark", "preview", "restore"):
        return history(d, folder)
    if a.startswith("cfg"):
        return configs(d, folder)
    if a == "export" and d.get("fmt") == "server":
        return server_export(folder)
    if a == "export" and d.get("fmt") == "prism":
        return prism_export(folder)
    if a == "side":
        if d["side"] not in ("both", "client", "server") or not key:
            raise RuntimeError("Choose both, client or server.")
        f = folder / next(m["path"] for m in info(folder)["mods"] if m["key"] == key)
        text, n = re.subn(r"(?m)^side = .*$", f'side = "{d["side"]}"', f.read_text(encoding="utf-8"))
        if not n:
            text = f'side = "{d["side"]}"\n' + text
        f.write_text(text, encoding="utf-8")
        pw(folder, "refresh")
    elif a == "describe":
        describe(d["pack"], d["desc"])
    elif a == "add":
        extra = ["--version-id", d["vid"]] if d.get("vid") else []
        if d.get("type") == "datapack":
            toml = folder / "pack.toml"
            text = toml.read_text()
            if "datapack-folder" not in text:
                line = 'datapack-folder = "config/paxi/datapacks"\n'
                toml.write_text(text.replace("[options]\n", "[options]\n" + line) if "[options]" in text else text + "\n[options]\n" + line)
        old = next((m for m in info(folder)["mods"] if m["id"] == d["id"]), None)
        pw(folder, "modrinth", "add", "--project-id", d["id"], *extra)
        if old:
            f = folder / old["path"]
            if f.exists():
                text = re.sub(r"(?m)^side = .*$", f'side = "{old["side"]}"', f.read_text(encoding="utf-8"))
                f.write_text(text, encoding="utf-8")
                pw(folder, "refresh")
                if old["pin"]:
                    pw(folder, "pin", old["key"])
    elif a in ("removemany", "updatemany"):
        mods = {m["key"]: m for m in info(folder)["mods"]}
        done, skipped, failed = 0, [], []
        for k in d["keys"]:
            if k not in mods:
                continue
            if a == "updatemany" and mods[k]["pin"]:
                skipped.append(mods[k]["name"])
                continue
            try:
                pw(folder, "remove" if a == "removemany" else "update", k)
                done += 1
            except Exception as e:
                failed.append(f"{mods[k]['name']}: {e}")
        msg = f"{'Removed' if a == 'removemany' else 'Checked for updates on'} {done} mods."
        if skipped:
            msg += " Skipped pinned: " + ", ".join(skipped)
        return msg + ("\nFailed: " + "\n".join(failed) if failed else "")
    elif a == "cfsearch":
        return cf_search(folder, d["term"], d["kind"])
    elif a == "cfpick":
        return cf_search(folder, d["term"], d["kind"], d["n"])
    elif a == "cf":
        lines = [x.strip() for x in d["text"].splitlines() if x.strip()]
        if len(lines) == 1:
            cfadd(folder, lines[0])
            return "Added."
        added, failed = 0, []
        for line in lines:
            try:
                cfadd(folder, line)
                added += 1
            except Exception as e:
                failed.append(f"{line}: {e}")
        return f"Added {added} of {len(lines)}." + ("\nFailed:\n" + "\n".join(failed) if failed else "")
    elif a in ("remove", "pin", "unpin", "update"):
        return pw(folder, a, key) or "Done."
    elif a == "note":
        data = notes(folder)
        data[key] = {"tag": d["tag"], "note": d["note"]}
        (folder / "notes.json").write_text(json.dumps(data))
    elif a == "export":
        source = "curseforge" if d.get("fmt") == "curseforge" else "modrinth"
        out = ROOT / "exports" / (f"{d['pack']}-curseforge.zip" if source == "curseforge" else f"{d['pack']}.mrpack")
        out.parent.mkdir(exist_ok=True)
        pw(folder, "refresh")
        log = pw(folder, source, "export", "-o", str(out))
        return f"Saved to {out}\n{log}"
    return "Done."
