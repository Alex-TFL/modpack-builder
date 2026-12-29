"""Settings and shared constants."""
import shutil
import threading
import os
from collections import deque
from pathlib import Path


PORT = 8765
ROOT = Path(os.environ.get("MODPACKS_DIR", Path.home() / "modpacks"))
HOSTS = (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
LOADERS = ("neoforge", "forge", "fabric")
LOCK, HITS = threading.Lock(), deque()
DESC = ROOT / "descriptions.json"
PACKNOTES = ROOT / "packnotes.json"
PACKICONS = ROOT / "packicons.json"
DIRS = {"mods": "mod", "resourcepacks": "resourcepack", "shaderpacks": "shader",
        "config/paxi/datapacks": "datapack", "datapacks": "datapack"}
BOOT = "https://github.com/packwiz/packwiz-installer-bootstrap/releases/latest/download/packwiz-installer-bootstrap.jar"
CHANGES = {"add": "Added or changed a mod", "cf": "Added from CurseForge", "cfpick": "Added from CurseForge", "remove": "Removed a mod",
    "removemany": "Removed mods", "update": "Updated a mod", "updatemany": "Updated mods", "pin": "Pinned a mod",
    "unpin": "Unpinned a mod", "side": "Changed where a mod runs", "cfgsave": "Saved a config",
    "cfgrestore": "Restored a config", "cfgremove": "Removed a config", "restore": "Restored an earlier state"}
SKIP = shutil.ignore_patterns(".git", "notes.json")
CATEGORY = {"mod": "mc-mods", "resourcepack": "texture-packs", "shader": "shaders", "datapack": "data-packs"}
STATIC = Path(__file__).resolve().parent / "static"
