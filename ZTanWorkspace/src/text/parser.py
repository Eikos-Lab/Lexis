"""戏剧原文 → 带负数标记的片段。BPE 后只需过滤或重编号。"""
from collections.abc import Iterable, Iterator
from enum import IntEnum
from itertools import groupby
from pathlib import Path

import msgpack
import regex as re

from src.text.pretokenizer import BOUNDARY

_NUM = r"[一二三四五六七八九十百零〇两0-9０-９]+"
_EOL = r"(?:\r?\n|\Z)"
_NAME = r"[\p{Han}·、]+"
_SCENE = rf"第{_NUM}场"


class Special(IntEnum):
    # 数值用于中间文件。声明顺序决定最终词表编号，新增项只在末尾追加。
    PAD = -15
    BOS = -3
    EOS = -4
    EOT = -5
    DOC_BOUNDARY = -2
    TITLE = -6
    ACT = -7
    SCENE = -8
    LOCATION = -9
    HEADING = -13
    SPEAKER = -11
    DIALOGUE = -12
    ACTION = -10
    TEXT = -14


class Parser:
    # 规则按优先级尝试。全角空格归入台词，换行归入前一段。
    RULES: dict[str, str] = {
        "ACT": rf"^第{_NUM}幕{_EOL}",
        "SCENE": rf"^{_SCENE}{_EOL}",
        "HEADING": rf"^(?:序幕|开场诗|开场白|收场白|尾声|歌){_EOL}",
        "ACTION": rf"^【[^\r\n]*{_EOL}",
        "SPEAKER": rf"^{_NAME}(?=\u3000)",
        "DIALOGUE": rf"(?<=^{_NAME})\u3000[^\r\n]*{_EOL}",
        "LOCATION": rf"(?<=^{_SCENE}\r?\n)[^\r\n]+{_EOL}",
        "TEXT": r"^[^\r\n]+(?:\r?\n|\Z)|^\r?\n|[\s\S]",
    }
    PATTERN = re.compile(
        "|".join(f"(?P<{label}>{rule})" for label, rule in RULES.items()),
        re.MULTILINE,
    )

    # 仅在台词里拆分完整的全角括号说明。行尾换行跟随说明。
    _aside = re.compile(r"（[^（）\r\n]*）(?:\r?\n)?")
    _verse = re.compile(rf"^{_NUM}(?=\u3000|\r?\n|\Z)")
    _cue = re.compile(r"^【(?:致辞者上(?:念)?[。：]|[^。\r\n]+唱：)$")

    @staticmethod
    def _parts(text: str, title: str | None) -> Iterator[tuple[str, str]]:
        """先识别行结构，再用当前发言和舞台提示解释续行。"""
        mode = "TEXT"
        for match in Parser.PATTERN.finditer(text):
            part, label = match.group(), match.lastgroup
            line = part.rstrip("\r\n")
            if match.start() == 0 and title and line == title:
                mode, label = "TEXT", "TITLE"
            elif mode == "SONG" and label in ("TEXT", "SPEAKER") and Parser._verse.fullmatch(line):
                label = "HEADING"
            elif label == "SPEAKER":
                mode = "DIALOGUE"
            elif label == "ACTION":
                if Parser._cue.fullmatch(line):
                    mode = "SONG" if line.endswith("唱：") else "DIALOGUE"
                elif line.endswith("哑剧登场。"):
                    mode = "ACTION"
                else:
                    mode = "TEXT"
            elif label == "HEADING":
                mode = "DIALOGUE" if line in ("开场诗", "开场白", "收场白") else "TEXT"
            elif label == "TEXT" and line.strip():
                label = "DIALOGUE" if mode == "SONG" else mode
            elif label != "DIALOGUE":
                mode = "TEXT"

            if label != "DIALOGUE" or "（" not in part:
                yield part, label
                continue
            start = 0
            for aside in Parser._aside.finditer(part):
                if start < aside.start():
                    yield part[start:aside.start()], "DIALOGUE"
                yield aside.group(), "ACTION"
                start = aside.end()
            if start < len(part):
                yield part[start:], "DIALOGUE"

    @staticmethod
    def _segments(text: str, title: str | None) -> Iterator[tuple[Special, str]]:
        # 同一段台词的续行不引入额外的分词边界，连续的舞台动作仍各自独立。
        for label, parts in groupby(Parser._parts(text, title), key=lambda item: item[1]):
            tag = Special[label]
            if tag == Special.DIALOGUE:
                yield tag, "".join(part for part, _ in parts)
            else:
                for part, _ in parts:
                    yield tag, part

    @staticmethod
    def parse(text: str, *, title: str | None = None) -> list[str | int]:
        """单篇文档。每段文字前有标记，署名发言的最后一段台词后有 EOT。"""
        result: list[str | int] = [Special.BOS]
        speaking = False
        turn_end = None

        for tag, part in Parser._segments(text, title):
            # 中途的动作不打断发言。收尾动作之前才是最后一句台词的终点。
            if tag not in (Special.DIALOGUE, Special.ACTION):
                if turn_end is not None:
                    result.insert(turn_end, Special.EOT)
                    turn_end = None
                speaking = tag == Special.SPEAKER

            result.extend((tag, part))
            if speaking and tag == Special.DIALOGUE:
                turn_end = len(result)

        if turn_end is not None:
            result.insert(turn_end, Special.EOT)
        result.append(Special.EOS)
        return result

    @staticmethod
    def parse_documents(
        documents: list[str], *, titles: list[str] | None = None
    ) -> list[str | int]:
        """只在文档之间放置硬边界，空文档也保留 BOS 和 EOS。"""
        if titles is not None and len(titles) != len(documents):
            raise ValueError("titles and documents must have the same length")
        result: list[str | int] = []
        for i, text in enumerate(documents):
            if i:
                result.append(Special.DOC_BOUNDARY)
            title = titles[i] if titles is not None else None
            result.extend(Parser.parse(text, title=title))
        return result

    @staticmethod
    def special_tokens() -> tuple[str, ...]:
        return tuple(Special.__members__)

    @staticmethod
    def special_ids(vocab_size: int) -> dict[str, int]:
        """从实际 BPE 词表大小开始，沿用已有模型的特殊 token 顺序。"""
        if vocab_size <= 0:
            raise ValueError("vocab_size must be positive")
        return {tag.name: i for i, tag in enumerate(Special, vocab_size)}

    @staticmethod
    def restore(
        tokens: Iterable[int],
        *,
        vocab_size: int,
        plain_path: Path | None = None,
        structure_path: Path | None = None,
    ) -> tuple[list[int], list[int]]:
        """一次遍历导出两种序列。plain 只保留文档间的 -1，structure 全为词表 ID。"""
        if plain_path and structure_path and plain_path.resolve() == structure_path.resolve():
            raise ValueError("plain and structure need different files")

        ids = Parser.special_ids(vocab_size)
        mapping = {tag.value: ids[tag.name] for tag in Special}
        plain: list[int] = []
        structure: list[int] = []
        for token in tokens:
            if 0 <= token < vocab_size:
                plain.append(token)
                structure.append(token)
            elif token == BOUNDARY:
                continue
            elif token == Special.DOC_BOUNDARY:
                plain.append(BOUNDARY)
            elif token in mapping:
                structure.append(mapping[token])
            else:
                raise ValueError(f"Unknown token {token}")

        for path, data in ((plain_path, plain), (structure_path, structure)):
            if path is not None:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(msgpack.packb(data))
        return plain, structure
