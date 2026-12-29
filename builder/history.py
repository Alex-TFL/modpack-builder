"""Snapshots, restore, rename and delete."""
import json
import re
import shutil
import time
from .config import DESC, PACKICONS, PACKNOTES, ROOT
from .packwiz import pw
from .store import descriptions, metafiles, packicons, packnotes, read, valid


def state(folder):
    out = {"loader": str(read(folder / "pack.toml")["versions"]), "mods": {}, "files": {}}
    for f, _ in metafiles(folder):
        m = read(f)
        out["mods"][f.relative_to(folder).as_posix()] = (m["name"], m["filename"], m.get("side", "both"), m.get("pin", False))
    for f in folder.glob("config/**/*"):
        if f.is_file():
            out["files"][f.relative_to(folder).as_posix()] = f.read_bytes()
    return out


def diff(a, b):
    lines = [] if a["loader"] == b["loader"] else [f"Versions: {a['loader']} to {b['loader']}"]
    x, y = a["mods"], b["mods"]
    for k in sorted({*x, *y}):
        if k not in x:
            lines.append(f"Added {y[k][0]} ({y[k][1]})")
        elif k not in y:
            lines.append(f"Removed {x[k][0]} ({x[k][1]})")
        elif x[k] != y[k]:
            old, new = x[k], y[k]
            what = f"{old[1]} to {new[1]}" if old[1] != new[1] else f"runs on {new[2]}, {'pinned' if new[3] else 'not pinned'}"
            lines.append(f"Changed {new[0]}: {what}")
    lines += [f"Config changed: {k}" for k in sorted({*a["files"], *b["files"]}) if a["files"].get(k) != b["files"].get(k)]
    return lines


def snapshots(name):
    return sorted((ROOT / ".history" / name).glob("*/meta.json"))


def history(d, folder):
    items = snapshots(folder.name)
    ids = [p.parent.name for p in items]
    if d["a"] == "history":
        states = [state(p.parent / "files") for p in items] + [state(folder)]
        return [{"id": ids[i], "changes": diff(states[i], states[i + 1]), **json.loads(p.read_text())}
                for i, p in enumerate(items)][::-1]
    i = ids.index(d["id"])
    if d["a"] == "mark":
        meta = json.loads(items[i].read_text())
        meta.update({k: d[k] for k in ("comment", "working") if k in d})
        items[i].write_text(json.dumps(meta))
        return "Saved."
    if d.get("after"):
        i += 1
    source = items[i].parent / "files"
    if d["a"] == "preview":
        return diff(state(folder), state(source))
    for f in folder.iterdir():
        if f.name not in ("notes.json", ".git"):
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    shutil.copytree(source, folder, dirs_exist_ok=True)
    return "Restored."


def manage(d, folder):
    name, stamp = folder.name, time.strftime("%Y%m%d-%H%M%S")
    stores = [(DESC, descriptions()), (PACKNOTES, packnotes()), (PACKICONS, packicons())]
    if d["a"] == "rename":
        new = d["new"].strip()
        if not valid(new) or (ROOT / new).exists():
            raise RuntimeError("That name is invalid or already used.")
        folder.rename(ROOT / new)
        toml = ROOT / new / "pack.toml"
        toml.write_text(re.sub(r"(?m)^name = .*$", lambda m: f"name = {json.dumps(new, ensure_ascii=False)}", toml.read_text(), count=1))
        pw(ROOT / new, "refresh")
        for kind in (".configs", ".history"):
            if (ROOT / kind / name).exists():
                shutil.rmtree(ROOT / kind / new, ignore_errors=True)
                (ROOT / kind / name).rename(ROOT / kind / new)
        for path, data in stores:
            if name in data:
                data[new] = data.pop(name)
                path.write_text(json.dumps(data))
        return "Renamed."
    trash = ROOT / ".trash" / f"{name}-{stamp}"
    trash.mkdir(parents=True)
    folder.rename(trash / "pack")
    for kind in (".configs", ".history"):
        if (ROOT / kind / name).exists():
            (ROOT / kind / name).rename(trash / kind[1:])
    for path, data in stores:
        if name in data:
            (trash / path.name).write_text(json.dumps(data.pop(name)))
            path.write_text(json.dumps(data))
    return f"Deleted. A copy is in {trash}"
