import os
import sys
import subprocess
import tempfile
import urllib.request

from utils import safe_download


def fetch_update_info(version_url: str, timeout=4):
    """Returns (remote_version, download_url) or (None, None) on failure."""
    try:
        with urllib.request.urlopen(version_url, timeout=timeout) as r:
            txt = r.read().decode("utf-8", errors="ignore")
        remote_v = None
        latest_url = None
        for line in txt.splitlines():
            s = line.strip()
            if s.lower().startswith("version:"):
                remote_v = s.split(":", 1)[1].strip()
            elif s.lower().startswith("latest:"):
                latest_url = s.split(":", 1)[1].strip().strip("`")
        return remote_v, latest_url
    except Exception:
        return None, None


def is_newer(remote: str, local: str) -> bool:
    try:
        def parse(v):
            return [int(x) for x in v.strip().split(".") if x.strip().isdigit()]
        return parse(remote) > parse(local)
    except Exception:
        return False


def download_and_swap(url: str, log=None):
    exe_path = sys.executable
    new_path = os.path.join(os.path.dirname(exe_path), "BetterCof_new.exe")
    if not safe_download(url, new_path, log):
        return
    if os.path.isfile(new_path):
        _invoke_updater(exe_path, new_path)


def _invoke_updater(old_path: str, new_path: str):
    try:
        bat_path = os.path.join(tempfile.gettempdir(), "bettercof_update.bat")
        lines = [
            "@echo off",
            "setlocal enableextensions",
            f'set OLD="{old_path}"',
            f'set NEW="{new_path}"',
            ":loop",
            "del %OLD% >nul 2>nul",
            "if exist %OLD% (",
            "  timeout /t 1 /nobreak >nul",
            "  goto loop",
            ")",
            "move /y %NEW% %OLD% >nul 2>nul",
            "start \"\" %OLD%",
            'del "%~f0"',
        ]
        with open(bat_path, "w", encoding="utf-8") as f:
            f.write("\r\n".join(lines) + "\r\n")
        subprocess.Popen(["cmd", "/c", "start", "/min", bat_path])
    except Exception:
        pass
