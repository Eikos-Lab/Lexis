"""Pure Python incremental BPE. No native extension required."""
import json
import time
from itertools import pairwise
from pathlib import Path

import cpp

Pair = tuple[int, int]
Positions = dict[Pair, set[int]]

class BPE:
    BOUNDARY = -1

    def __init__(self, tokens: list[int] | Path, vocab_size):
        if isinstance(tokens, Path):
            with open(tokens, "r") as file:
                tokens: list[int] = json.load(file)
        self.bpe_cpp = cpp.BPE(tokens, vocab_size)
        self.merge: dict[tuple[int, int], int] = {}

    def train(self, target_vocab_size, *, path: Path | None = None):
        cpp_train_start = time.perf_counter()
        self.merge = self.bpe_cpp.train(target_vocab_size)
        cpp_train_end = time.perf_counter()
        if path:
            with open(path, "w") as file:
                json.dump(self.merge, file)
        return cpp_train_end - cpp_train_start

    def vocab_size(self):
        return 256 + len(self.merge)

    @staticmethod
    def encode(
            tokens: list[int],
            merges: dict[tuple[int, int], int] | Path
    ) -> list[int]:
        if isinstance(merges, Path):
            with open(merges, "r")as file:
                merges: dict[tuple[int, int], int] = json.load(file)
        encoded_tokens: list[int] = []
        for k, v in merges.items():
            for pair in pairwise(tokens):
                if pair == k:
                    encoded_tokens.append(v)
                    continue
                else:
                    encoded_tokens.append(pair[0])
        return encoded_tokens

    @staticmethod
    def decode(
            tokens: list[int],
            merges: dict[tuple[int, int], int] | Path
    ) -> list[int]:
        if isinstance(merges, Path):
            with open(merges, "r")as file:
                merges: dict[tuple[int, int], int] = json.load(file)
        decoded_tokens: list[int] = []
        for k, v in reversed(merges.items()):
            for t in tokens:
                if t == v:
                    decoded_tokens.append(k[0])
                    decoded_tokens.append(k[1])
                else:
                    decoded_tokens.append(t)

        return decoded_tokens
