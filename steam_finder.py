"""Locate Left 4 Dead 2 cfg directory via Windows Registry and common Steam paths."""

import os
import re
from typing import List, Optional

try:
    import winreg
except ImportError:
    winreg = None  # type: ignore


L4D2_SUBPATH = os.path.join("steamapps", "common", "Left 4 Dead 2", "left4dead2", "cfg")


def _get_steam_path_from_registry() -> Optional[str]:
    if winreg is None:
        return None
    for hive, key_path in (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
    ):
        try:
            with winreg.OpenKey(hive, key_path) as key:
                val, _ = winreg.QueryValueEx(key, "SteamPath")
                if val and os.path.isdir(val):
                    return os.path.normpath(val)
        except OSError:
            continue
    return None


def _get_library_folders(steam_path: str) -> List[str]:
    folders = [steam_path]
    vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
    if os.path.isfile(vdf_path):
        try:
            with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            for match in re.findall(r'"path"\s+"([^"]+)"', content):
                normalized = os.path.normpath(match.replace("\\\\", "\\"))
                if os.path.isdir(normalized) and normalized not in folders:
                    folders.append(normalized)
        except OSError:
            pass
    return folders


def find_l4d2_cfg_dir() -> Optional[str]:
    """Return path to left4dead2/cfg if found, otherwise None."""
    candidates: List[str] = []

    steam_path = _get_steam_path_from_registry()
    if steam_path:
        for lib in _get_library_folders(steam_path):
            candidates.append(os.path.join(lib, L4D2_SUBPATH))

    for common in (
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        r"D:\SteamLibrary",
        r"E:\SteamLibrary",
    ):
        candidates.append(os.path.join(common, L4D2_SUBPATH))

    for path in candidates:
        if os.path.isdir(path):
            return path
    return None
