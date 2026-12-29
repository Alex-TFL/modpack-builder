"""Turning CurseForge, Modrinth and Prism files into packs."""
import base64
import hashlib
import zipfile
import json
import re
import shutil
import tempfile
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from .config import HITS, ROOT
from .configs import inside
from .packwiz import create, pw
from .store import valid


def version_files(hashes):
    req = urllib.request.Request("https://api.modrinth.com/v2/version_files",
        json.dumps({"hashes": hashes, "algorithm": "sha1"}).encode(),
        {"Content-Type": "application/json", "User-Agent": "modpack-builder/2.0"})
    HITS.append(time.time())
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def import_pack(d):
    name = d["pack"]
    if not valid(name) or (ROOT / name).exists():
        raise RuntimeError("That pack name is invalid or already used.")
    ROOT.mkdir(parents=True, exist_ok=True)
    folder, failed = ROOT / name, []
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "pack.zip"
        src.write_bytes(base64.b64decode(d["data"].split(",", 1)[1]))
        z = zipfile.ZipFile(src)
        files = [n for n in z.namelist() if not n.endswith("/")]

        def copy(prefix, skip=()):
            for n in files:
                rel = n[len(prefix):]
                if n.startswith(prefix) and rel not in skip:
                    dest = inside(folder, rel)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(n))

        def attempt(label, *args):
            try:
                pw(folder, *args)
                return True
            except Exception as e:
                failed.append(f"{label}: {str(e)[-200:]}")

        try:
            if "manifest.json" in files:
                folder.mkdir()
                pw(folder, "curseforge", "import", str(src))
                toml = folder / "pack.toml"
                toml.write_text(re.sub(r"(?m)^name = .*$", lambda m: f"name = {json.dumps(name, ensure_ascii=False)}", toml.read_text(), count=1))
            elif "modrinth.index.json" in files:
                index = json.loads(z.read("modrinth.index.json"))
                deps = index["dependencies"]
                loader, key = next((l, k) for l, k in (("neoforge", "neoforge"), ("forge", "forge"), ("fabric", "fabric-loader")) if k in deps)
                create(name, deps["minecraft"], loader, deps[key])
                found = version_files([f["hashes"]["sha1"] for f in index["files"]])
                for f in index["files"]:
                    v, label = found.get(f["hashes"]["sha1"]), Path(f["path"]).name
                    if v:
                        attempt(label, "modrinth", "add", "--project-id", v["project_id"], "--version-id", v["id"])
                    else:
                        failed.append(f"{label}: not found on Modrinth")
                copy("overrides/")
                copy("client-overrides/")
            else:
                top = next((n[:-len("mmc-pack.json")] for n in files if n.endswith("mmc-pack.json")), None)
                if top is None:
                    raise RuntimeError("This is not a CurseForge, Modrinth or Prism pack.")
                parts = {c["uid"]: c.get("version") for c in json.loads(z.read(top + "mmc-pack.json"))["components"]}
                loader, uid = next((l, u) for l, u in (("neoforge", "net.neoforged"), ("forge", "net.minecraftforge"), ("fabric", "net.fabricmc.fabric-loader")) if u in parts)
                create(name, parts["net.minecraft"], loader, parts[uid])
                game = next((top + g for g in ("minecraft/", ".minecraft/") if any(n.startswith(top + g) for n in files)), top + "minecraft/")
                known = set()
                for n in files:
                    if n.startswith(game + "mods/.index/") and n.endswith(".toml"):
                        m = tomllib.loads(z.read(n).decode())
                        up = m.get("update", {})
                        if "curseforge" in up:
                            ok = attempt(m["name"], "curseforge", "add", "--addon-id", str(up["curseforge"]["project-id"]), "--file-id", str(up["curseforge"]["file-id"]))
                        elif "modrinth" in up:
                            ok = attempt(m["name"], "modrinth", "add", "--project-id", up["modrinth"]["mod-id"], "--version-id", up["modrinth"]["version"])
                        else:
                            continue
                        if ok:
                            known.add(m["filename"])
                jars = {hashlib.sha1(z.read(n)).hexdigest(): n for n in files
                        if n.startswith(game + "mods/") and n.endswith(".jar") and n.rsplit("/", 1)[1] not in known}
                for sha, v in (version_files(list(jars)) if jars else {}).items():
                    if attempt(jars[sha], "modrinth", "add", "--project-id", v["project_id"], "--version-id", v["id"]):
                        known.add(jars[sha].rsplit("/", 1)[1])
                for sub_dir in ("config", "resourcepacks", "shaderpacks"):
                    for n in files:
                        if n.startswith(f"{game}{sub_dir}/"):
                            dest = inside(folder, n[len(game):])
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            dest.write_bytes(z.read(n))
                for n in jars.values():
                    jar = n.rsplit("/", 1)[1]
                    if jar not in known:
                        (folder / "mods").mkdir(exist_ok=True)
                        (folder / "mods" / jar).write_bytes(z.read(n))
                        failed.append(f"{jar}: unidentified, kept as a file")
            (folder / ".packwizignore").write_text("notes.json\n*.mrpack\n")
            pw(folder, "refresh")
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
    return "Imported." + ("\nCheck these:\n" + "\n".join(failed) if failed else "")
