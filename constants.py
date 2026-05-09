import os
import sys

DEFAULT_DIR = (
    r"C:\Program Files (x86)\Steam\steamapps\common\Cry of Fear"
    if sys.platform == "win32"
    else os.path.expanduser("~/.local/share/Steam/steamapps/common/Cry of Fear")
)
VERSION = "0.3"
BASE_RAW = "https://raw.githubusercontent.com/caixax/better-cof-bucket/refs/heads/main/"
VERSION_URL = BASE_RAW + "version.txt"
if sys.platform == "win32":
    PLUGINS_APPDATA_DIR = os.path.join(os.environ.get("APPDATA", ""), "BetterCof", "plugins")
else:
    PLUGINS_APPDATA_DIR = os.path.join(os.path.expanduser("~"), ".local", "share", "BetterCof", "plugins")

PLUGIN_DEFS = [
    {
        "id": "rebuilt_simon_123",
        "name": "Rebuilt Simon 1.2.3",
        "group": "simon",
        "crashrpt": "cd",
        "files": [
            ("RebuiltSimonCoFManager.dll", "addons", BASE_RAW + "RebuiltSimonCoFManager.dll"),
            ("cdCrashRpt.dll", "cl_dlls", BASE_RAW + "cdCrashRpt.dll"),
        ],
    },
    {
        "id": "rebuilt_simon_112",
        "name": "RebuiltSimon 1.1.2",
        "group": "simon",
        "crashrpt": "old",
        "files": [
            ("RebuiltSimon.dll", "addons", BASE_RAW + "RebuiltSimon.dll"),
            ("oldCrashRpt.dll", "cl_dlls", BASE_RAW + "oldCrashRpt.dll"),
        ],
    },
    {
        "id": "rebuilt_simon_111",
        "name": "RebuiltSimon 1.1.1",
        "group": "simon",
        "crashrpt": "old",
        "files": [
            ("RebuiltSimon111.dll", "addons", BASE_RAW + "RebuiltSimon111.dll"),
            ("oldCrashRpt.dll", "cl_dlls", BASE_RAW + "oldCrashRpt.dll"),
        ],
    },
    {
        "id": "madsimon",
        "name": "MadSimon",
        "group": "simon",
        "crashrpt": "old",
        "files": [
            ("MadSimon.dll", "addons", BASE_RAW + "MadSimon.dll"),
            ("oldCrashRpt.dll", "cl_dlls", BASE_RAW + "oldCrashRpt.dll"),
        ],
    },
    {
        "id": "bunnymodxt",
        "name": "BunnymodXT",
        "group": None,
        "crashrpt": "old",
        "files": [
            ("BunnymodXT.dll", "addons", BASE_RAW + "BunnymodXT.dll"),
            ("oldCrashRpt.dll", "cl_dlls", BASE_RAW + "oldCrashRpt.dll"),
        ],
    },
]

ASPECT_RESOLUTIONS = {
    "4:3":   [(640, 480), (800, 600), (1024, 768), (1152, 864), (1280, 960), (1440, 1080), (1600, 1200), (1920, 1440)],
    "5:4":   [(720, 576), (1280, 1024)],
    "16:9":  [(1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160)],
    "16:10": [(1280, 800), (1440, 900), (1680, 1050), (1920, 1200)],
    "Other": [],
}
