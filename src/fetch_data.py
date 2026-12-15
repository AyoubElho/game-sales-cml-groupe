"""Download the exact dataset snapshot described by the versioned manifest."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/dataset.json"


def fetch():
    manifest = json.loads(MANIFEST.read_text())
    target = MANIFEST.parent / manifest["filename"]
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == manifest["sha256"]:
        print(f"Dataset verified: {target}")
        return
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        try:
            with urlopen(manifest["url"], timeout=120) as response:
                while chunk := response.read(1024 * 1024):
                    temporary.write(chunk)
            temporary.flush()
            if hashlib.sha256(temp_path.read_bytes()).hexdigest() != manifest["sha256"]:
                raise ValueError("Downloaded dataset checksum mismatch")
            os.chmod(temp_path, 0o644)
            os.replace(temp_path, target)
        finally:
            temp_path.unlink(missing_ok=True)
    print(f"Dataset downloaded and verified: {target}")


if __name__ == "__main__":
    fetch()
