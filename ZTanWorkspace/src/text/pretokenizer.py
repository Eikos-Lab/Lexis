import json

BOUNDARY: int = -1

from pathlib import Path
import regex as re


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
            path: str | Path | None = None
    ) -> list[str]:
        if pattern is not None:
            if isinstance(pattern, str):
                pattern = re.compile(pattern)
        else:
            pattern = PreTokenizer.PATTERN
        document: list[str] = pattern.findall(text)
        if path:
            PreTokenizer._save(path, [document])
        return document

    @staticmethod
    def split_documents(
        documents: list[str] | dict[str, str],
        *,
        pattern: str | None = None,
        path: str | Path | None = None
    ) -> list[list[str]]:
        if pattern is not None:
            if isinstance(pattern, str):
                pattern = re.compile(pattern)
        else:
            pattern = PreTokenizer.PATTERN
        texts: list[str] = documents.values() if isinstance(documents, dict) else documents
        documents = [PreTokenizer.split(text, pattern=pattern, path=path) for text in texts]
        if path:
            PreTokenizer._save(path, documents)
        return documents

    @staticmethod
    def _save(path: str | Path, documents:list[list[str]]) -> None:
        with open(path, "w") as file:
            json.dump(documents, file, ensure_ascii=False)



