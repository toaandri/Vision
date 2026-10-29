import csv
import json
from pathlib import Path

from vision.storage.repository import session_info


def compare_sessions(database: Path, session_ids: list[str], expected_count=None):
    infos = [session_info(database, sid) for sid in session_ids]
    if len(infos) != 2:
        raise ValueError("Sélectionnez exactement deux sessions.")
    a, b = infos
    if a["status"] != "completed" or b["status"] != "completed":
        raise ValueError("La comparaison exige deux analyses terminées.")
    if Path(a["source"]).resolve() != Path(b["source"]).resolve():
        raise ValueError("Les deux sessions doivent utiliser la même vidéo.")
    if a["details"].get("source_sha256") != b["details"].get("source_sha256"):
        raise ValueError("Les sessions ne correspondent pas au même contenu vidéo.")
    if a["metrics"]["frames"] != b["metrics"]["frames"]:
        raise ValueError("Les sessions ne couvrent pas le même nombre d’images.")
    if a["details"].get("rules") != b["details"].get("rules"):
        raise ValueError("Utilisez les mêmes règles pour comparer les comptages.")
    rows = []
    for info in infos:
        counted = sum(c["count"] for c in info["counts"] if c["kind"] == "crossing")
        mean_fps = info["metrics"]["fps"]
        row = {
            "session": info["id"],
            "tracker": info["config"].get("tracker", "kalman"),
            "source": info["source"],
            "frames": info["metrics"]["frames"],
            "fps": mean_fps,
            "latency_ms": info["metrics"]["mean_latency_ms"],
            "memory_mb": info["details"].get("peak_memory_mb", 0),
            "tracks": info["metrics"]["tracks"],
            "counted": counted,
            "expected": expected_count if expected_count is not None else "",
            "absolute_error": abs(counted - expected_count) if expected_count is not None else "",
            "relative_error_percent": abs(counted - expected_count) / expected_count * 100
            if expected_count is not None and expected_count > 0
            else "",
        }
        rows.append(row)
        row.update(
            config_json=json.dumps(info["config"], ensure_ascii=False),
            rules_json=json.dumps(info["details"].get("rules", []), ensure_ascii=False),
            versions_json=json.dumps(info["versions"], ensure_ascii=False),
            machine_json=json.dumps(info["details"].get("machine", {}), ensure_ascii=False),
            source_sha256=info["details"].get("source_sha256", ""),
            model_sha256=info["details"].get("model_sha256", ""),
        )
    return rows


def export_comparison(path: Path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
