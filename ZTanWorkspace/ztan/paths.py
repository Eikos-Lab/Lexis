from pathlib import Path
def project_root() -> Path:
    for path in Path(__file__).resolve().parents:
        if Path(path / "pyproject.toml").is_file():
            return path

    raise FileNotFoundError("Project root not found")

ROOT = project_root()
WORKSPACE = project_root() / "ZTanWorkspace"
DATA = WORKSPACE / "data"
