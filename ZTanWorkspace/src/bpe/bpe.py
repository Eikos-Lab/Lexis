import time
from functools import lru_cache
from itertools import pairwise, chain
from pathlib import Path

import msgpack

import cpp
from src.text.parser import Parser


class BPE:
    def __init__(self, tokens: list[int] | Path, vocab_size):
        if isinstance(tokens, Path):
            tokens = msgpack.unpackb(tokens.read_bytes())
        self.bpe_cpp = cpp.BPE(tokens, vocab_size)
        self.merge: list[list[int]] = []

    def train(self, target_vocab_size, *, path: Path | None = None):
        cpp_train_start = time.perf_counter()
        self.merge = self.bpe_cpp.train(target_vocab_size)
        cpp_train_end = time.perf_counter()
        if path:
            path.write_bytes(msgpack.packb(self.merge))
        return cpp_train_end - cpp_train_start

    def vocab_size(self):
        return 256 + len(self.merge)

    def get_tokens(self):
        return self.bpe_cpp.get_tokens()

    @staticmethod
    def decode(tokens: list[int], vocab: dict[int, bytes] | Path):
        if isinstance(vocab, Path):
            vocab = msgpack.unpackb(vocab.read_bytes(), strict_map_key=False)
        buffer = bytearray()

        for t in tokens:
            if t >= 0:
                buffer.extend(vocab[t])

        return buffer.decode("utf-8", errors="replace")

    @staticmethod
    def vocabulary(merges: list[list[int]] | Path, *, path: Path | None = None) -> dict[int, bytes]:
        if isinstance(merges, Path):
            merges = msgpack.unpackb(merges.read_bytes())

        vocab = {
            i: bytes([i])
            for i in range(256)
        }
        for a, b, new_id in merges:
            vocab[new_id] = vocab[a] + vocab[b]
        # 补上特殊 tokens
        vocab.update({
            token_id: f"<|{name}|>".encode()
            for name, token_id in Parser.special_ids(len(vocab)).items()
        })
        if path:
            path.write_bytes(msgpack.packb(vocab))

        return vocab

    @staticmethod
    def encode(tokens: list[int] | Path, merges: list[list[int]] | Path) -> list[int]:
        """按训练时的 ID 顺序应用已有规则。负数原样通过，合并不会跨过标记。"""
        if isinstance(tokens, Path):
            tokens = msgpack.unpackb(tokens.read_bytes())
        if isinstance(merges, Path):
            merges = msgpack.unpackb(merges.read_bytes())
        ranks = {(a, b): new for a, b, new in merges}

        @lru_cache(maxsize=32768)
        def encode_piece(piece: bytes) -> tuple[int, ...]:
            # 同一优先级从左到右。新产生的 pair 总是比当前规则更晚。
            values = list(piece)
            while len(values) > 1:
                best = None
                for j, pair in enumerate(pairwise(values)):
                    rank = ranks.get(pair)
                    if rank is not None and (best is None or rank < best):
                        best, index = rank, j
                if best is None:
                    break
                values[index:index + 2] = [best]
            return tuple(values)

        result = []
        start = 0
        for i, token in enumerate(tokens):
            if token < 0:
                if start < i:
                    result.extend(encode_piece(bytes(tokens[start:i])))
                result.append(token)
                start = i + 1
        if start < len(tokens):
            result.extend(encode_piece(bytes(tokens[start:])))
        return result
