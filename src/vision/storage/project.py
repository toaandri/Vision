import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from vision.core.models import Project


def save_project(project: Project, path: Path) -> None:
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(project.model_dump_json(indent=2))
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_project(path: Path) -> Project:
    project = Project.model_validate_json(path.read_text(encoding="utf-8"))
    if project.format_version != 1:
        raise ValueError("Version de projet non prise en charge.")
    return project
