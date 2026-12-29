"""Prism instance and server zips."""
import base64
import json
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from .config import BOOT, ROOT
from .packwiz import pw
from .store import info


def install(folder, side, dest):
    if not shutil.which("java"):
        raise RuntimeError("Java was not found on your PATH.")
    pw(folder, "refresh")
    jar = ROOT / ".tools" / "packwiz-installer-bootstrap.jar"
    if not jar.exists():
        jar.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(BOOT, str(jar) + ".tmp")
        Path(str(jar) + ".tmp").replace(jar)
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(jar, dest)
    r = subprocess.run(["java", "-jar", jar.name, "-g", "-s", side, str(folder / "pack.toml")],
                       cwd=dest, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1200)
    if r.returncode:
        raise RuntimeError((r.stdout + r.stderr).strip()[-5000:])
    for extra in [*dest.glob("packwiz-installer*.jar"), dest / "packwiz.json"]:
        extra.unlink(missing_ok=True)


def server_export(folder):
    with tempfile.TemporaryDirectory() as tmp:
        install(folder, "server", Path(tmp))
        (ROOT / "exports").mkdir(exist_ok=True)
        out = shutil.make_archive(str(ROOT / "exports" / f"{folder.name}-server"), "zip", tmp)
    v = info(folder)
    return f"Saved to {out}\nInstall {v['loader']} {v['ver']} for Minecraft {v['mc']} on the server."


def prism_export(folder):
    v = info(folder)
    uid = {"neoforge": "net.neoforged", "forge": "net.minecraftforge", "fabric": "net.fabricmc.fabric-loader"}[v["loader"]]
    parts = [{"uid": "net.minecraft", "version": v["mc"], "important": True}, {"uid": uid, "version": v["ver"]}]
    if v["loader"] == "fabric":
        parts.insert(1, {"uid": "net.fabricmc.intermediary", "version": v["mc"]})
    key = "default"
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        install(folder, "client", top / "minecraft")
        if v["icon"]:
            key = "pack-" + re.sub(r"\W", "-", folder.name)
            (top / f"{key}.png").write_bytes(base64.b64decode(v["icon"].split(",", 1)[1]))
        (top / "instance.cfg").write_text(f"[General]\nConfigVersion=1.2\nInstanceType=OneSix\nname={folder.name}\niconKey={key}\n", encoding="utf-8")
        (top / "mmc-pack.json").write_text(json.dumps({"components": parts, "formatVersion": 1}))
        (ROOT / "exports").mkdir(exist_ok=True)
        out = shutil.make_archive(str(ROOT / "exports" / f"{folder.name}-prism"), "zip", tmp)
    return f"Saved to {out}"
