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
    TRAIN = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_train.bin")
    TEST = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_test.bin")
    VAL = Path(Data.ROOT / "tokenized" / "pretokenized" / "pretokenized_val.bin")

class BYTE(Data):
    TRAIN = Path(Data.ROOT / "tokenized" / "byte" / "byte_train.bin")
    TEST = Path(Data.ROOT / "tokenized" / "byte" / "byte_test.bin")
    VAL = Path(Data.ROOT / "tokenized" / "byte" / "byte_val.bin")

class BPE(Data):
    MERGES = Path(Data.ROOT / "tokenized" / "bpe" / "bpe_merges.bin")
    VOCAB = Path(Data.ROOT / "tokenized" / "bpe" / "bpe_vocab.bin")

class FINAL(Data):
    TRAIN_TOKENS_PLAIN = Path(Data.ROOT / "tokenized" / "final" / "train_plain_tokens.bin")
    TRAIN_TOKENS_STRUCTURE = Path(Data.ROOT / "tokenized" / "final" / "train_structure_tokens.bin")
    VAL_TOKENS_PLAIN = Path(Data.ROOT / "tokenized" / "final" / "val_plain_tokens.bin")
    VAL_TOKENS_STRUCTURE = Path(Data.ROOT / "tokenized" / "final" / "val_structure_tokens.bin")
    TEST_TOKENS_PLAIN = Path(Data.ROOT / "tokenized" / "final" / "test_plain_tokens.bin")
    TEST_TOKENS_STRUCTURE = Path(Data.ROOT / "tokenized" / "final" / "test_structure_tokens.bin")

    TOKENS_STRUCTURE = Path(Data.ROOT / "tokenized" / "final" / "structure_tokens.bin")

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

