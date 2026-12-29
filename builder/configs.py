"""The config editor."""
import json
import shutil
import tomllib
from pathlib import Path
from .config import ROOT
from .packwiz import pw


def inside(base, rel):
    p = (base / rel).resolve()
    if not p.is_relative_to(base.resolve()):
        raise RuntimeError("Invalid file path.")
    return p


def configs(d, folder):
    base = ROOT / ".configs" / folder.name
    orig, edit, ship = base / "orig", base / "edit", folder / "config"
    if d["a"] == "cfgimport":
        src = Path(d["path"].strip()).expanduser() / "config"
        if not src.is_dir():
            raise RuntimeError("No config folder there. Choose the instance's minecraft folder.")
        for f in src.rglob("*"):
            rel = f.relative_to(src)
            if f.is_file() and f.suffix in (".toml", ".json", ".json5", ".properties", ".cfg", ".txt", ".snbt"):
                for dest in (orig / rel, edit / rel):
                    if not (ship / rel).exists():
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy(f, dest)
        return "Configs imported. Files already in the pack were left alone."
    if d["a"] == "cfglist":
        return [{"path": f.relative_to(edit).as_posix(), "ship": (ship / f.relative_to(edit)).exists()}
                for f in sorted(edit.rglob("*")) if f.is_file()]
    f, packed = inside(edit, d["file"]), inside(ship, d["file"])
    if d["a"] == "cfgread":
        return f.read_text(encoding="utf-8", errors="replace")
    warning = ""
    if d["a"] == "cfgsave":
        f.write_text(d["text"], encoding="utf-8")
        try:
            if f.suffix == ".toml":
                tomllib.loads(d["text"])
            elif f.suffix == ".json":
                json.loads(d["text"])
        except ValueError as e:
            warning = f" Warning, check the syntax: {e}"
    if d["a"] == "cfgrestore" and inside(orig, d["file"]).exists():
        shutil.copy(inside(orig, d["file"]), f)
    if d["a"] == "cfgremove":
        packed.unlink(missing_ok=True)
    else:
        packed.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, packed)
    pw(folder, "refresh")
    return ("Removed from exports." if d["a"] == "cfgremove" else "Saved and included in exports.") + warning
