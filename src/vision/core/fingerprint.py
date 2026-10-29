import hashlib
from pathlib import Path


def fingerprint(path: Path, cancelled=None):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            if cancelled is not None and cancelled.is_set():
                raise InterruptedError("Préparation interrompue.")
            digest.update(block)
    return digest.hexdigest()
