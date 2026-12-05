"""取语料：37 个剧本 XML → data/raw/，逐个对 data/plays.csv 里的 sha256。

    uv run tools/fetch_corpus.py                 # 从 GitHub 取（固定在 commit 931158f）
    uv run tools/fetch_corpus.py --zip 某.zip    # 或者从手头的 zip 解出来

31 部朱译 + 6 部他译（plays.csv 的 translator 列）。只用标准库。
"""

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw"
MANIFEST = REPO / "data" / "plays.csv"
SOURCE = "https://github.com/edent/xn--jlQ54W7yPemW.org.git"
COMMIT = "931158f0fb0e11c497dd300fac9297eb8d7221b4"


def nfc(name: str) -> str:  # macOS 有时把中文文件名存成 NFD
    return unicodedata.normalize("NFC", name)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify() -> list[str]:
    on_disk = {nfc(p.name): p for p in RAW.glob("*.xml")}
    problems = []
    for row in csv.DictReader(MANIFEST.open(encoding="utf-8")):
        p = on_disk.pop(row["file"], None)
        if p is None:
            problems.append(f"缺少 {row['file']}")
        elif sha256(p) not in (row["sha256"], row["sha256_orig"]):
            problems.append(f"校验和不符 {row['file']}")
    return problems + [f"多出来的文件 {n}" for n in sorted(on_disk)]


def from_github() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        git = ["git", "-C", tmp]
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", SOURCE, tmp],
                       check=True)  # fmt: skip
        subprocess.run([*git, "sparse-checkout", "set", "--no-cone", "/src/preprocessed/*.xml"],
                       check=True)  # fmt: skip
        subprocess.run([*git, "-c", "advice.detachedHead=false", "checkout", "-q", COMMIT],
                       check=True)  # fmt: skip
        for f in Path(tmp, "src", "preprocessed").glob("*.xml"):
            shutil.copy2(f, RAW / nfc(f.name))


def from_zip(path: str) -> None:
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            name = nfc(Path(info.filename).name)
            if name.endswith(".xml") and not name.startswith("._"):
                (RAW / name).write_bytes(zf.read(info))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", help="从 zip 解出，而不是从 GitHub 取")
    args = ap.parse_args()
    if RAW.is_dir() and not verify():
        print(f"语料已就绪：{RAW}")
        return 0
    if RAW.is_dir():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)
    from_zip(args.zip) if args.zip else from_github()
    problems = verify()
    for p in problems:
        print("  ✗", p)
    if problems:
        return 1
    print(f"语料就绪：{RAW}（37 个 XML，校验和全部一致）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
