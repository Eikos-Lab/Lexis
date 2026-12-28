from pathlib import Path

import msgpack

from src.text.pretokenizer import BOUNDARY


class ByteTokenizer:
    @staticmethod
    def encode_pre(
        tokens_pre: list[str | int] | Path, *, path: Path | None = None
    ) -> list[int]:
        if isinstance(tokens_pre, Path):
            tokens_pre = msgpack.unpackb(tokens_pre.read_bytes())
        tokens: list[int] = []
        for piece in tokens_pre:
            if isinstance(piece, str):
                tokens.extend(ByteTokenizer.encode(piece))
                tokens.append(BOUNDARY)
            elif isinstance(piece, int) and piece < 0:
                tokens.append(int(piece))
            else:
                raise ValueError(f"Expected text or a negative marker, got {piece!r}")
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(msgpack.packb(tokens))
        return tokens

    @staticmethod
    def encode(sentence: str) -> bytes:
        return sentence.encode("utf-8")

    @staticmethod
    def decode(list_or_path: Path | list[int]) -> str:
        tokens = list_or_path
        if isinstance(tokens, Path):
            tokens = msgpack.unpackb(tokens.read_bytes())
        return bytes(t for t in tokens if t >= 0).decode("utf-8", errors="replace")
