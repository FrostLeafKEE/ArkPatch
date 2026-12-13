"""Resolve the local Steam installation. No account or login data is needed."""
import json
import os
import re
import winreg
from pathlib import Path

APP_ID = "2399830"
GAME = "ARK Survival Ascended"
home = Path(os.environ["LOCALAPPDATA"]) / "ArkPatch"
backups = Path(os.environ.get("ARKPATCH_BACKUPS") or home / "Backups")
settings = home / "active.json"


def client_path():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            value = winreg.QueryValueEx(key, "SteamPath")[0]
        if Path(value).is_absolute():
            return Path(value)
    except OSError:
        pass
    return Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"


def find_game(client):
    """Return the unique local library containing ARK. Refuse ambiguous installs."""
    libraries = {client}
    folders = client / "steamapps" / "libraryfolders.vdf"
    if folders.is_file():
        for value in re.findall(r'(?im)^\s*"path"\s+"([^"]+)"', folders.read_text(encoding="utf-8-sig")):
            path = Path(value.replace("\\\\", "\\"))
            if re.fullmatch(r"[a-zA-Z]:", path.drive) and path.is_absolute():
                libraries.add(path)
    candidates = [directory / "steamapps" for directory in libraries
                  if (directory / "steamapps" / f"appmanifest_{APP_ID}.acf").is_file()]
    # Keep imports usable for the isolated tests on machines without Steam.
    if len(candidates) != 1:
        return None
    return candidates[0] / "common" / GAME


def validate_paths():
    if installation is None:
        raise RuntimeError("未找到唯一的方舟安装记录。请先用 Steam 安装游戏，并检查库目录。")
    for folder in (root, home, backups, steam):
        if not re.fullmatch(r"[A-Za-z]:", folder.drive) or not folder.is_absolute() or folder.resolve() != folder:
            raise RuntimeError("仅支持无链接的本地绝对路径。")
    if not (steam / "steam.exe").is_file() or not root.is_dir() or not acf.is_file():
        raise RuntimeError("Steam 或方舟安装目录不完整。")
    if any(p.is_relative_to(acf.parent) for p in (backups, home)):
        raise RuntimeError("备份和缓存必须位于 Steam 游戏库之外。")
    if (not re.search(r'(?i)"installdir"\s+"ARK Survival Ascended"', acf.read_text(encoding="utf-8-sig"))
            or acf.resolve() != acf or acf.stat().st_nlink != 1):
        raise RuntimeError("Steam 安装路径不匹配，请核对游戏库。")


def configured():
    if not settings.exists():
        return home / "no-project", backups / "no-project", ""
    s = json.loads(settings.read_bytes())
    if not re.fullmatch(r"[0-9]+-[0-9]+", s["job"]) or not re.fullmatch("[0-9a-f]{64}", s["hash"]):
        raise RuntimeError("Invalid project")
    if s.get("game") != str(root) or s.get("backups") != str(backups):
        raise RuntimeError("游戏或备份路径已变化，请核对上次的任务记录。")
    return home / s["job"], backups / ("Patch-" + s["job"]) / "recovery", s["hash"]


steam = client_path()
installation = find_game(steam)
root = installation or steam / "steamapps" / "common" / GAME
acf = root.parents[1] / f"appmanifest_{APP_ID}.acf"
workspace, vault, index_hash = configured()
cache = workspace / "patch-cache"
