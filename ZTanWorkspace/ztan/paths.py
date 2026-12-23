from os import mkdir
from pathlib import Path

def project_root() -> Path:
    for path in Path(__file__).resolve().parents:
        if Path(path / "pyproject.toml").is_file():
            return path

    raise FileNotFoundError("Project root not found")

ROOT = project_root()
WORKSPACE = project_root() / "ZTanWorkspace"

class Data:

    ROOT = Path(WORKSPACE / "data")
    CLEAN = Path(ROOT / "clean")
    TRAIN = Path(CLEAN / "train")
    TEST = Path(CLEAN / "test")
    VAL = Path(CLEAN / "val")

class Pretokenized(Data):
    TRAIN = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_train.json")
    TEST = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_test.json")
    VAL = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_val.json")

class BYTE(Data):
    TRAIN = Path(Data.ROOT / "tokenized" / "byte" / "byte_train.json")
    TEST = Path(Data.ROOT / "tokenized" / "byte" / "byte_test.json")
    VAL = Path(Data.ROOT / "tokenized" / "byte" / "byte_val.json")

class BPE(Data):
    MERGES = Path(Data.ROOT / "tokenized" / "bpe" / "bpe_merges.json")

def create_workspace():
    all_paths: list[Path] = []
    for k, v in vars(Data).items():
        if k.startswith("_"):
            continue
        all_paths.append(v)
    for cls in Data.__subclasses__():
        for k, v in vars(cls).items():
            if k.startswith("_"):
                continue
            all_paths.append(v)
    for path in all_paths:
        if path.exists():
            continue
        if path.suffix:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        else:
            path.mkdir(parents=True, exist_ok=True)

