import winreg

_REG_PATH = r"Software\BetterCof"

_DEFAULTS = {
    "first_run_done": False,
    "dir": "",
    "w": 1920,
    "h": 1080,
    "windowed": True,
    "gl": True,
    "bpp16": False,
    "menu2d": True,
    "raw": True,
    "heap": 1536000,
    "custom": "",
    "adv_enabled": False,
    "adv_name": "",
    "adv_language": 0,
    "adv_brightness": 0.0,
    "adv_contrast": 0.0,
    "adv_screenblur": False,
    "adv_bump": False,
    "adv_specular": False,
    "adv_highspecular": False,
    "adv_cg_water": False,
    "adv_weather": False,
    "adv_ripples": False,
    "adv_subtitles": False,
    "adv_cheapweaponsmoke": False,
    "adv_smokeparticlelimit": 100,
    "adv_noiseeffect": False,
    "adv_noiseamount": 0.0,
    "adv_vignette": False,
    "adv_propdistance": False,
    "adv_nodoubletapdodge": False,
    "adv_bloodeffects": False,
    "adv_posteffects": False,
    "adv_cameraeffect": False,
}


def load() -> dict:
    result = dict(_DEFAULTS)
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_PATH)
    except OSError:
        return result
    try:
        for name, default in _DEFAULTS.items():
            try:
                val, _ = winreg.QueryValueEx(k, name)
                if isinstance(default, bool):
                    result[name] = bool(int(val))
                elif isinstance(default, int):
                    result[name] = int(val)
                elif isinstance(default, float):
                    result[name] = float(val)
                else:
                    result[name] = str(val)
            except Exception:
                pass
    finally:
        winreg.CloseKey(k)
    return result


def save(data: dict):
    try:
        k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, _REG_PATH)
    except Exception:
        return
    try:
        for name, value in data.items():
            try:
                if isinstance(value, bool):
                    winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))
                elif isinstance(value, int):
                    winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))
                else:
                    winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))
            except Exception:
                pass
    finally:
        winreg.CloseKey(k)


def delete():
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _REG_PATH)
    except Exception:
        pass


def set_first_run_done():
    save({"first_run_done": True})
