"""Mod loader version lists."""
import json
import urllib.error
import urllib.parse
import urllib.request


def loader_versions(loader, mc):
    def fetch(url):
        req = urllib.request.Request(url, headers={"User-Agent": "modpack-builder/2.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    if loader == "fabric":
        return [x["version"] for x in fetch("https://meta.fabricmc.net/v2/versions/loader")]
    if loader == "forge":
        data = fetch("https://files.minecraftforge.net/net/minecraftforge/forge/maven-metadata.json")
        return [v.split("-")[1] for v in data.get(mc, [])][::-1]
    n = mc.split(".")
    if n[0] == "1":
        prefix = f"{n[1]}.{n[2] if len(n) > 2 else 0}."
    else:
        prefix = ".".join((n + ["0"])[:3]) + "."
    data = fetch("https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge")
    return [v for v in data["versions"] if v.startswith(prefix)][::-1]
