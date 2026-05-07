import os
import shutil

from PyQt5 import QtWidgets

from constants import PLUGIN_DEFS, PLUGINS_APPDATA_DIR
from utils import file_exists, safe_download


class PluginManager:
    def __init__(self, log_cb):
        self._log = log_cb

    # ── Lookups ──────────────────────────────────────────────────────────────

    def get_def(self, plugin_id):
        return next((p for p in PLUGIN_DEFS if p["id"] == plugin_id), None)

    def cache_dir(self, plugin_id) -> str:
        return os.path.join(PLUGINS_APPDATA_DIR, plugin_id)

    def game_subdir(self, dir_path: str, subdir: str) -> str:
        return os.path.join(dir_path, "cryoffear", subdir)

    # ── State detection ──────────────────────────────────────────────────────

    def is_cached(self, plugin_id) -> bool:
        p = self.get_def(plugin_id)
        d = self.cache_dir(plugin_id)
        return all(file_exists(os.path.join(d, fname)) for fname, _, _ in p["files"])

    def is_active(self, plugin_id, dir_path) -> bool:
        p = self.get_def(plugin_id)
        fname, subdir, _ = p["files"][0]
        return file_exists(os.path.join(self.game_subdir(dir_path, subdir), fname))

    def active_simon_id(self, dir_path) -> str | None:
        for p in PLUGIN_DEFS:
            if p["group"] == "simon" and self.is_active(p["id"], dir_path):
                return p["id"]
        return None

    def _old_crashrpt_needed_without(self, plugin_id, dir_path) -> bool:
        for p in PLUGIN_DEFS:
            if p["id"] != plugin_id and p["crashrpt"] == "old" and self.is_active(p["id"], dir_path):
                return True
        return False

    # ── Actions ──────────────────────────────────────────────────────────────

    def install(self, plugin_id) -> bool:
        p = self.get_def(plugin_id)
        d = self.cache_dir(plugin_id)
        os.makedirs(d, exist_ok=True)
        self._log(f"Downloading {p['name']}...")
        for fname, _, url in p["files"]:
            if not safe_download(url, os.path.join(d, fname), self._log):
                return False
        self._log(f"{p['name']} download complete")
        return True

    def activate(self, plugin_id, dir_path, parent_widget=None) -> bool:
        p = self.get_def(plugin_id)

        if not self.is_cached(plugin_id):
            QtWidgets.QMessageBox.warning(
                parent_widget, "Not Downloaded",
                f"{p['name']} is not downloaded yet.\nClick Download first."
            )
            return False

        if p["group"] == "simon":
            active_id = self.active_simon_id(dir_path)
            if active_id and active_id != plugin_id:
                self.deactivate(active_id, dir_path)
            if p["crashrpt"] == "cd" and self.is_active("bunnymodxt", dir_path):
                ret = QtWidgets.QMessageBox.question(
                    parent_widget, "Plugin Conflict",
                    f"{p['name']} uses cdCrashRpt.dll which is incompatible with BunnymodXT.\n"
                    "BunnymodXT will be automatically disabled. Continue?",
                    QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                    QtWidgets.QMessageBox.No,
                )
                if ret != QtWidgets.QMessageBox.Yes:
                    return False
                self.deactivate("bunnymodxt", dir_path)

        elif plugin_id == "bunnymodxt":
            active_id = self.active_simon_id(dir_path)
            if active_id:
                active_p = self.get_def(active_id)
                if active_p["crashrpt"] == "cd":
                    QtWidgets.QMessageBox.warning(
                        parent_widget, "Plugin Conflict",
                        f"BunnymodXT requires oldCrashRpt.dll but {active_p['name']} uses cdCrashRpt.dll.\n"
                        "Switch to a Simon plugin that uses oldCrashRpt first, or deactivate the current one."
                    )
                    return False

        cache = self.cache_dir(plugin_id)
        for fname, subdir, _ in p["files"]:
            dst_dir = self.game_subdir(dir_path, subdir)
            os.makedirs(dst_dir, exist_ok=True)
            try:
                shutil.copy2(os.path.join(cache, fname), os.path.join(dst_dir, fname))
            except Exception as e:
                self._log(f"Failed to deploy {fname}: {e}")
                return False

        self._log(f"{p['name']} activated")
        return True

    def deactivate(self, plugin_id, dir_path):
        p = self.get_def(plugin_id)
        for fname, subdir, _ in p["files"]:
            dst = os.path.join(self.game_subdir(dir_path, subdir), fname)
            if not file_exists(dst):
                continue
            if fname == "oldCrashRpt.dll" and self._old_crashrpt_needed_without(plugin_id, dir_path):
                continue
            try:
                os.remove(dst)
            except Exception:
                pass
        self._log(f"{p['name']} deactivated")
