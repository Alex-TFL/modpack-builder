"""Everything that runs the packwiz program."""
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from .config import CATEGORY, LOADERS, ROOT
from .store import read, valid


def pw(folder, *args):
    r = subprocess.run(["packwiz", *args, "-y"], cwd=folder, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=600)
    if r.returncode:
        raise RuntimeError((r.stdout + r.stderr).strip()[-5000:])
    return r.stdout.strip()


def create(name, mc, loader, version=""):
    if not valid(name) or loader not in LOADERS:
        raise RuntimeError("A pack name cannot start with a dot or contain / \\\\ : * ? \" < > |")
    folder = ROOT / name
    folder.mkdir(parents=True, exist_ok=False)
    try:
        pick = [f"--{loader}-version", version] if version else [f"--{loader}-latest"]
        pw(folder, "init", "--name", name, "--author", "me", "--version", "1.0.0",
           "--mc-version", mc, "--modloader", loader, *pick)
        (folder / ".packwizignore").write_text("notes.json\n*.mrpack\n")
        pw(folder, "refresh")
    except Exception:
        shutil.rmtree(folder)
        raise
    return folder


def cfadd(folder, text):
    text = text.strip()
    ids = re.fullmatch(r"(\d+)\s+(\d+)", text)
    if ids:
        pw(folder, "curseforge", "add", "--addon-id", ids[1], "--file-id", ids[2])
    elif re.match(r"https://(www\.)?curseforge\.com/minecraft/", text):
        pw(folder, "curseforge", "add", text.split("?")[0])
    else:
        raise RuntimeError("Paste a CurseForge link, or a project ID and file ID.")


def cf_search(folder, term, kind, choice=None):
    """Runs packwiz's own search in a scratch pack, so nothing real changes until a result is picked."""
    term = term.strip()
    if not term or term.startswith("-") or "://" in term:
        raise RuntimeError("Type a name to search for.")
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        shutil.copy(folder / "pack.toml", scratch)
        (scratch / "index.toml").write_text('hash-format = "sha256"\n')
        p = subprocess.Popen(["packwiz", "curseforge", "add", term, "--category", CATEGORY[kind]], cwd=tmp,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        timer = threading.Timer(90, p.kill)
        timer.start()
        out, picked, declined = "", False, False
        try:
            while chunk := p.stdout.read1(4096):
                out += chunk.decode(errors="replace")
                if "Choose a number" in out and not picked:
                    if choice is None:
                        break
                    p.stdin.write(f"{int(choice)}\n".encode())
                    p.stdin.flush()
                    picked = True
                if "Would you like to add" in out and not declined:
                    p.stdin.write(b"n\n")
                    p.stdin.flush()
                    declined = True
        finally:
            timer.cancel()
            p.kill()
            p.wait()
        new = list(scratch.glob("*/*.pw.toml"))
        if choice is None:
            found = [{"n": int(n), "name": text.strip()} for n, text in re.findall(r"(?m)^\s*(\d+)\)\s*\*?\s*(.+)$", out) if n != "0"]
            if not found and new:
                found = [{"n": 1, "name": read(new[0])["name"]}]
            if not found:
                raise RuntimeError("No results from packwiz.\n" + out[-600:])
            return found
        if not new:
            raise RuntimeError("packwiz did not add that result.\n" + out[-600:])
        up = read(new[0])["update"]["curseforge"]
    pw(folder, "curseforge", "add", "--addon-id", str(up["project-id"]), "--file-id", str(up["file-id"]))
    return "Added."
