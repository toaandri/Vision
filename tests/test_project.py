import pytest

from vision.core.models import Project
from vision.storage.project import load_project, save_project


def test_roundtrip(tmp_path):
    project = Project(
        name="Démo",
        zones=[{"name": "Zone", "vertices": [[0, 0], [1, 1]]}],
        rules=[{"type": "duration", "seconds": 3}],
    )
    path = tmp_path / "project.json"
    save_project(project, path)
    assert load_project(path) == project


def test_unsupported_version(tmp_path):
    path = tmp_path / "project.json"
    path.write_text('{"format_version": 999}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_project(path)
