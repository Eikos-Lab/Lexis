"""
Lexis 语料：读 data/clean 的剧本，按 corpus/split.tsv 分成训练、验证、测试三份。

划分以场为单位，split.tsv 一场一行：
- test：《麦克白》《第十二夜》整部；
- val：其余 21 部各一整场，random.Random(0) 按剧名顺序对每部调用一次 randrange(场数)；
- train：其余各场。

切场：一场的正文开始后，再遇到“第X幕”“序幕”“开场诗”“开场白”“第X场”，就开始新的一场。
剧名和第一场之前的开场白、开场诗归入第一场，收场诗归入最后一场。

"""

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


def _project_root() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "pyproject.toml").is_file():
            return p
    raise FileNotFoundError("找不到仓库根目录（含 pyproject.toml 的目录）")


ROOT = _project_root()
CLEAN = ROOT / "data" / "clean"
SPLIT = ROOT / "corpus" / "split.tsv"
PARTS = ("train", "val", "test")

_LINE = re.compile(r"[^\n]*\n|[^\n]+\Z")  # 只按 \n 分行，保留行尾，拼回去等于原文
_SCENE = re.compile(r"第[一二三四五六七八九十]+场")
_ACT = re.compile(r"第[一二三四五六七八九十]+幕|序幕")
_PROLOGUE = re.compile(r"开场诗|开场白")


@dataclass(frozen=True)
class Scene:
    play: str
    act: str  # 第一幕……第五幕，或“序幕”
    scene: str  # 第一场、第二场……
    text: str

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.play, self.act, self.scene)


def load_plays(folder: Path = CLEAN) -> dict[str, str]:
    """{剧名: 全文}，按剧名排序。"""
    paths = sorted(folder.glob("*.txt"))
    if not paths:
        raise FileNotFoundError(f"{folder} 里没有剧本：先运行 ZChenWorkspace/tools/clean_corpus.py")
    return {unicodedata.normalize("NFC", p.stem): p.read_text(encoding="utf-8") for p in paths}


def scenes(play: str, text: str) -> list[Scene]:
    """把一部剧切成场。各场的 text 依次拼起来等于原文。"""
    lines = _LINE.findall(text)
    out: list[Scene] = []
    start = 0
    act = scene_act = scene_name = ""
    in_scene = False  # 当前这一场的正文是否已经开始
    for i, line in enumerate(lines):
        s = line.rstrip("\n")
        is_scene = _SCENE.fullmatch(s) is not None
        is_act = _ACT.fullmatch(s) is not None
        if in_scene and (is_scene or is_act or _PROLOGUE.fullmatch(s)):
            out.append(Scene(play, scene_act, scene_name, "".join(lines[start:i])))
            start, in_scene = i, False
        if is_act:
            act = s
        if is_scene:
            if not act:
                raise ValueError(f"{play}：{s} 之前没有幕标题")
            scene_act, scene_name, in_scene = act, s, True
    if not scene_name:
        raise ValueError(f"{play}：没有找到任何“第X场”")
    out.append(Scene(play, scene_act, scene_name, "".join(lines[start:])))
    return out


def load_split(path: Path = SPLIT) -> dict[tuple[str, str, str], str]:
    """{(剧名, 幕, 场): train/val/test}"""
    split: dict[tuple[str, str, str], str] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            key = (row["play"], row["act"], row["scene"])
            if row["split"] not in PARTS:
                raise ValueError(f"{path.name}：{key} 的 split 是 {row['split']!r}")
            if key in split:
                raise ValueError(f"{path.name}：{key} 出现了两次")
            split[key] = row["split"]
    return split


def labelled_scenes(
    plays: dict[str, str] | None = None,
    split: dict[tuple[str, str, str], str] | None = None,
) -> list[tuple[Scene, str]]:
    """全部场和它们所属的那一份，按剧名、场的顺序。split.tsv 和剧本对不上就报错。"""
    plays = load_plays() if plays is None else plays
    split = load_split() if split is None else split
    out = [(s, split.get(s.key, "")) for name, text in plays.items() for s in scenes(name, text)]
    missing = [s.key for s, part in out if not part]
    extra = set(split) - {s.key for s, _ in out}
    if missing or extra:
        raise ValueError(f"split.tsv 和剧本对不上：缺 {missing[:3]}，多 {sorted(extra)[:3]}")
    return out


def documents(
    part: str,
    plays: dict[str, str] | None = None,
    split: dict[tuple[str, str, str], str] | None = None,
) -> list[str]:
    """一份数据的文档列表。

    train、test：每部剧一个文档，只留这一份的场，按原顺序接起来。
    val：每场一个文档。
    """
    if part not in PARTS:
        raise ValueError(f"part 只能是 {PARTS}，收到 {part!r}")
    docs: dict[str, list[str]] = {}
    for s, p in labelled_scenes(plays, split):
        if p == part:
            key = f"{s.play}/{s.act}/{s.scene}" if part == "val" else s.play
            docs.setdefault(key, []).append(s.text)
    return ["".join(texts) for texts in docs.values()]


if __name__ == "__main__":
    rows = labelled_scenes()
    total = sum(len(s.text) for s, _ in rows)
    print(f"{'':6}{'文档':>6}{'场':>6}{'字符':>10}{'占比':>8}")
    for part in PARTS:
        chars = sum(len(s.text) for s, p in rows if p == part)
        n_scenes = sum(p == part for _, p in rows)
        print(f"{part:6}{len(documents(part)):>6}{n_scenes:>6}{chars:>10}{chars / total:>8.1%}")
    print(f"{'合计':5}{'':>6}{len(rows):>6}{total:>10}")
    print("验证场：", "、".join(f"{s.play}{s.act}{s.scene}" for s, p in rows if p == "val"))
