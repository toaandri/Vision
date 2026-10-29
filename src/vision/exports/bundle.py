import csv
import json
from fractions import Fraction
from pathlib import Path

import av

from vision.analysis.overlay import Overlay
from vision.analysis.trajectories import track_metrics
from vision.core.fingerprint import fingerprint
from vision.core.models import SpatialRule
from vision.core.time import local_now
from vision.exports.report import create_report
from vision.storage.repository import frame_points, iter_rows, session_info
from vision.video.reader import VideoReader


def export_annotated_video(database, info, target, progress=lambda *_: None, cancelled=None):
    if info["metrics"]["frames"] <= 0:
        raise ValueError("Cette session ne contient aucune image analysée à exporter.")
    expected_hash = info["details"].get("source_sha256")
    if expected_hash and fingerprint(Path(info["source"]), cancelled) != expected_hash:
        raise ValueError("La vidéo source a changé depuis cette analyse. Export vidéo interrompu.")
    rules = [SpatialRule.model_validate(r) for r in info["details"].get("rules", [])]
    overlay = Overlay()
    with VideoReader(info["source"]) as reader:
        with av.open(str(target), "w") as output:
            stream = output.add_stream(
                "libx264", rate=Fraction(reader.fps).limit_denominator(10000)
            )
            stream.width, stream.height = (
                reader.width + reader.width % 2,
                reader.height + reader.height % 2,
            )
            stream.pix_fmt = "yuv420p"
            stream.time_base = Fraction(1, 90000)
            stream.codec_context.time_base = Fraction(1, 90000)
            stream.options = {"crf": "20", "preset": "fast"}
            for i in range(info["metrics"]["frames"]):
                if cancelled is not None and cancelled.is_set():
                    raise InterruptedError("Export annulé : fichiers incomplets signalés.")
                frame = reader.read()
                if frame is None:
                    raise ValueError("La source est plus courte que la session analysée.")
                points = frame_points(database, info["id"], frame.index)
                rendered = overlay.draw(frame.image, points, rules)
                vf = av.VideoFrame.from_ndarray(rendered, format="bgr24")
                vf = vf.reformat(width=stream.width, height=stream.height, format="yuv420p")
                vf.pts = round(frame.timestamp * 90000)
                vf.time_base = Fraction(1, 90000)
                for packet in stream.encode(vf):
                    output.mux(packet)
                progress(i + 1, info["metrics"]["frames"])
            for packet in stream.encode():
                output.mux(packet)


def export_bundle(
    database: Path,
    session_id: str,
    folder: Path,
    video=False,
    progress=lambda *_: None,
    cancelled=None,
):
    info = session_info(database, session_id)
    if info["status"] == "running":
        raise ValueError("Attendez la fin ou arrêtez l’analyse avant d’exporter.")
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "INCOMPLET.txt").write_text(
        "Export en cours : ne pas utiliser comme résultat final.", encoding="utf-8"
    )
    try:
        (folder / "session.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        event_fields = [
            "id",
            "session_id",
            "rule_id",
            "rule_name",
            "track_id",
            "label",
            "timestamp",
            "frame",
            "kind",
            "direction",
            "duration",
        ]
        with (folder / "evenements.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, event_fields)
            writer.writeheader()
            for row in iter_rows(database, session_id, "events"):
                writer.writerow(json.loads(row["data"]))
        with (folder / "comptages.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, ["rule", "label", "kind", "direction", "count"])
            writer.writeheader()
            writer.writerows(info["counts"])
        point_fields = [
            "track_id",
            "frame",
            "timestamp",
            "label",
            "class_id",
            "confidence",
            "state",
            "x1",
            "y1",
            "x2",
            "y2",
        ]
        with (folder / "trajectoires.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, point_fields)
            writer.writeheader()
            for row in iter_rows(database, session_id, "points"):
                p = json.loads(row["data"])
                p.update(dict(zip(["x1", "y1", "x2", "y2"], p.pop("bbox"))))
                p.setdefault("class_id", 0)
                p.setdefault("confidence", 1)
                writer.writerow(p)
        with (folder / "resultats.json").open("w", encoding="utf-8") as handle:
            handle.write('{"format_version":1,"session":')
            json.dump(info, handle, ensure_ascii=False)
            for table in ("events", "points", "frames"):
                handle.write(f',"{table}":[')
                first = True
                for row in iter_rows(database, session_id, table):
                    if cancelled is not None and cancelled.is_set():
                        raise InterruptedError("Export annulé.")
                    if not first:
                        handle.write(",")
                    first = False
                    json.dump(
                        json.loads(row["data"])
                        if "data" in row
                        else {**row, "detections": json.loads(row["detections"])},
                        handle,
                        ensure_ascii=False,
                    )
                handle.write("]")
            handle.write(',"track_metrics":[')
            for i, metrics in enumerate(track_metrics(database, session_id)):
                if i:
                    handle.write(",")
                json.dump(metrics, handle, ensure_ascii=False)
            handle.write("]}")
        with (folder / "mesures-trajectoires.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as handle:
            fields = [
                "track_id",
                "label",
                "start_seconds",
                "end_seconds",
                "visible_seconds",
                "distance_pixels",
                "observed_frames",
                "dx_pixels",
                "dy_pixels",
                "direction_degrees",
                "mean_speed_pixels_per_second",
            ]
            writer = csv.DictWriter(handle, fields)
            writer.writeheader()
            writer.writerows(track_metrics(database, session_id))
        create_report(folder / "rapport.pdf", info)
        if video:
            export_annotated_video(
                database, info, folder / "video-annotee.mp4", progress, cancelled
            )
        manifest = {
            "created_at": local_now().isoformat(),
            "session_id": session_id,
            "status": info["status"],
            "partial_analysis": info["status"] != "completed",
            "video_audio": False,
            "files": [p.name for p in folder.iterdir() if p.name != "INCOMPLET.txt"],
        }
        (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        (folder / "INCOMPLET.txt").unlink()
        return folder
    except Exception as exc:
        (folder / "INCOMPLET.txt").write_text(f"Export incomplet : {exc}", encoding="utf-8")
        raise
