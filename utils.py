import os
import urllib.request


def file_exists(path: str) -> bool:
    return os.path.isfile(path)


def dir_exists(path: str) -> bool:
    return os.path.isdir(path)


def safe_download(url: str, dest: str, log=None) -> bool:
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        urllib.request.urlretrieve(url, dest)
        try:
            os.remove(dest + ":Zone.Identifier")
        except Exception:
            pass
        if log:
            log(f"Downloaded: {os.path.basename(dest)}")
        return True
    except Exception as e:
        if log:
            log(f"Download failed: {os.path.basename(dest)} — {e}")
        return False
