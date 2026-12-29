import math
import random
from collections import Counter
from collections.abc import Sequence

import msgpack

from src.text.pretokenizer import BOUNDARY
from ztan import paths


class Unigram:
    def __init__(self, vocab_size):
        self.__tokens: list[int] = []
        self.__count: dict[int, int] = {}
        self.__total: int = 0
        self.__vocab_size = vocab_size
        self.__alpha = 1e-3

    def train(self, tokens) -> None:
        if tokens is None:
            tokens: list[int] = msgpack.unpackb(paths.FINAL.TRAIN_TOKENS_PLAIN.read_bytes())
        self.__tokens = [
            t for t in tokens
            if t != BOUNDARY
        ]
        frequency = Counter(self.__tokens)

        self.__total = frequency.total()
        self.__count = {
            k: v
            for k, v in frequency.items()
        }

    # 统一上下文接口
    def predict(self, context: Sequence[int], token: int) -> float:
        _ = context  # 一元模型不依赖上文，显式忽略以对齐统一接口
        # Add-α 平滑：分子分母均需用括号包住，且分母需乘以词表大小以保证概率和为 1
        return (self.__count.get(token, 0) + self.__alpha) / (self.__total + self.__alpha * self.__vocab_size)

    @property
    def lam(self) -> float:
        return self.__alpha

    def generate(self,
                 length: int,
                 temperature: float = 1.0) -> list[int]:

        if temperature < 0:
            raise ValueError("Temperature must be non-negative")

        if temperature == 0:
            best = max(self.__count, key=self.__count.get)
            return [best] * length

        keys = list(self.__count.keys())
        values = list(self.__count.values())

        values = [
            (v / self.__total) ** (1 / temperature)
            for v in values
        ]

        return random.choices(
            population=keys,
            weights=values,
            k=length
        )