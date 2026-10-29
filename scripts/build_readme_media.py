"""Génère les GIFs du README à partir de la vraie fenêtre et d'une session de recette."""

import io
import os
import time
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "tmp" / "recette"
OUTPUT = ROOT / "docs" / "media"


def settle(app, seconds=0.15):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.005)


def snapshot(window):
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not window.grab().save(buffer, "PNG"):
        raise RuntimeError("Impossible de capturer la fenêtre.")
    picture = Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGB")
    picture.thumbnail((1080, 760), Image.Resampling.LANCZOS)
    return picture


def save_gif(name, pictures, durations):
    # Palette commune : évite le scintillement des couleurs entre les images.
    samples = Image.new("RGB", (270, 160 * len(pictures)))
    for index, picture in enumerate(pictures):
        sample = picture.copy()
        sample.thumbnail((270, 160), Image.Resampling.LANCZOS)
        samples.paste(sample, (0, index * 160))
    palette = samples.quantize(colors=192)
    frames = [picture.quantize(palette=palette, dither=Image.Dither.NONE) for picture in pictures]
    target = OUTPUT / name
    frames[0].save(
        target, save_all=True, append_images=frames[1:], duration=durations,
        loop=0, optimize=True, disposal=1,
    )
    with Image.open(target) as result:
        total = 0
        for index in range(result.n_frames):
            result.seek(index)
            total += result.info.get("duration", 0)
        print(f"{name}: {result.n_frames} images, {total / 1000:.1f} s, {target.stat().st_size} octets")


def main():
    database = WORK / "vision.sqlite3"
    if not database.is_file():
        raise SystemExit("Préparer d'abord la recette avec scripts/validate_workflow.py.")
    os.environ["VISION_DATA_DIR"] = str(WORK)
    from vision.storage.repository import session_info, sessions
    from vision.ui.theme import apply_theme
    from vision.ui.window import MainWindow

    OUTPUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    apply_theme(app)
    window = MainWindow()
    window.resize(1440, 920)
    window.show()
    try:
        window.load_session(session_info(database, sessions(database)[-1]["id"]), False)
        deadline = time.monotonic() + 15
        while window.canvas.image is None and time.monotonic() < deadline:
            settle(app, 0.02)
        if window.canvas.image is None:
            raise RuntimeError("La session de référence n'a pas été chargée.")
        window.shell.stage(1)
        settle(app)
        window.seek_to(0)
        settle(app, 0.3)
        pictures = [snapshot(window)]
        durations = [800]
        window.toggle_pause()
        deadline = time.monotonic() + 30
        while window.frame_index < 109 and time.monotonic() < deadline:
            settle(app, 0.1)
            pictures.append(snapshot(window))
            durations.append(100)
        if window.frame_index != 109:
            raise RuntimeError("La relecture n'a pas atteint la fin de la séquence.")
        durations[-1] = 1500
        save_gif("suivi-et-comptage.gif", pictures, durations)

        window.worker.paused.set()
        window.seek_to(62)
        settle(app, 0.5)
        pictures, durations = [], []
        for page in ("atelier", "reglages", "results", "sessions", "atelier"):
            if page == "atelier":
                window.shell.stage(1)
            elif page == "reglages":
                window.shell.stage(2)
            else:
                window.shell.navigate(page)
            settle(app, 0.6)
            pictures.append(snapshot(window))
            durations.append(1800)
        save_gif("parcours-interface.gif", pictures, durations)
    finally:
        window.close()
        deadline = time.monotonic() + 15
        while window.isVisible() and time.monotonic() < deadline:
            settle(app, 0.02)


if __name__ == "__main__":
    main()
