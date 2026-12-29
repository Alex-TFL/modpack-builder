"""Reading packs and the app's own saved data."""
import json
import re
import secrets
import tomllib
from .config import DESC, DIRS, LOADERS, PACKICONS, PACKNOTES, ROOT


def read(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def notes(folder):
    p = folder / "notes.json"
    return json.loads(p.read_text()) if p.exists() else {}


def descriptions():
    return json.loads(DESC.read_text()) if DESC.exists() else {}


def describe(name, text):
    data = descriptions()
    data[name] = text.strip()
    DESC.write_text(json.dumps(data))


def packnotes():
    return json.loads(PACKNOTES.read_text(encoding="utf-8")) if PACKNOTES.exists() else {}


def packicons():
    return json.loads(PACKICONS.read_text()) if PACKICONS.exists() else {}


def valid(name):
    bad = r'/\\:*?"<>|\x00-\x1f'
    return bool(re.fullmatch(f"[^.{bad}][^{bad}]{{0,50}}", name)) and name != "exports"


def metafiles(folder):
    return [(f, kind) for d, kind in DIRS.items() for f in sorted((folder / d).glob("*.pw.toml"))]


def info(folder):
    v = read(folder / "pack.toml")["versions"]
    loader = next((x for x in LOADERS if x in v), "")
    mods = []
    for f, kind in metafiles(folder):
        m, key = read(f), f.name.removesuffix(".pw.toml")
        up = m.get("update", {})
        mods.append({"key": key, "type": kind, "path": f.relative_to(folder).as_posix(), "name": m["name"], "file": m["filename"], "pin": m.get("pin", False),
                     "id": up.get("modrinth", {}).get("mod-id"), "cf": "curseforge" in up, "side": m.get("side", "both"), "vid": up.get("modrinth", {}).get("version"),
                     "note": notes(folder).get(key, {})})
    return {"name": folder.name, "mc": v["minecraft"], "loader": loader, "ver": v.get(loader, ""),
            "desc": descriptions().get(folder.name, ""), "notes": packnotes().get(folder.name, ""), "icon": packicons().get(folder.name, ""), "mods": mods}


def token():
    f = ROOT / ".token"
    if not f.exists():
        ROOT.mkdir(parents=True, exist_ok=True)
        f.write_text(secrets.token_hex(8))
        f.chmod(0o600)
    return f.read_text().strip()
