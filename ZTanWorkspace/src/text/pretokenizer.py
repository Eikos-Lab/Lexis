from pathlib import Path

import msgpack
import regex as re

BOUNDARY = -1  # 预分词软边界，训练完 BPE 后移除。


class PreTokenizer:
    # Standard: o200k_base
    PATTERNS = (
        # 1. 文字与英文缩写
        r"[^\r\n\p{L}\p{N}]?"
        r"[\p{Lu}\p{Lt}\p{Lm}\p{Lo}\p{M}]*"
        r"[\p{Ll}\p{Lm}\p{Lo}\p{M}]+"
        r"(?i:'s|'t|'re|'ve|'m|'ll|'d)?",
        # 2. 大写文字组合
        r"[^\r\n\p{L}\p{N}]?"
        r"[\p{Lu}\p{Lt}\p{Lm}\p{Lo}\p{M}]+"
        r"[\p{Ll}\p{Lm}\p{Lo}\p{M}]*"
        r"(?i:'s|'t|'re|'ve|'m|'ll|'d)?",
        # 3. 数字
        r"\p{N}{1,3}",
        # 4. 标点与符号
        r" ?[^\s\p{L}\p{N}]+[\r\n/]*",
        # 5. 换行
        r"\s*[\r\n]+",
        # 6. 空白与负向前瞻
        r"\s+(?!\S)",
        # 7. 剩余空白
        r"\s+",
    )
    PATTERN = re.compile("|".join(PATTERNS))

    @staticmethod
    def split(
        text: str,
        *,
        pattern: str | re.Pattern | None = None,
        path: str | Path | None = None,
    ) -> list[str]:
        if isinstance(pattern, str):
            pattern = re.compile(pattern)
        pieces = (pattern or PreTokenizer.PATTERN).findall(text)
        if path is not None:
            Path(path).write_bytes(msgpack.packb([pieces]))
        return pieces

    @staticmethod
    def split_segments(
        segments: list[str | int], *, path: Path | None = None
    ) -> list[str | int]:
        """只分割文字，原样传递结构标记。"""
        pieces: list[str | int] = []
        for segment in segments:
            if isinstance(segment, str):
                pieces.extend(PreTokenizer.split(segment))
            else:
                pieces.append(segment)
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(msgpack.packb(pieces))
        return pieces
