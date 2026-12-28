import math
import random
from collections import Counter

import msgpack

from src.text.pretokenizer import BOUNDARY
from ztan import paths


class Unigram:
    def __init__(self):
        self.__tokens: list[int] = []
        self.__probs: dict[int, float] = {}

    def train(self, tokens) -> None:
        if tokens is None:
            tokens: list[int] = msgpack.unpackb(paths.FINAL.TRAIN_TOKENS_PLAIN.read_bytes())
        self.__tokens = [
            t for t in tokens
            if t != BOUNDARY
        ]
        frequency = Counter(self.__tokens)

        total = frequency.total()
        self.__probs = {
            k: v / total
            for k, v in frequency.items()
        }

    def performance(self) -> dict[str, str]:
        pfm_dict: dict[str, str] = {}
        self.__entropy(pfm_dict)
        self.__perplexity(pfm_dict)
        return pfm_dict

    def predict(self, token: int) -> float:
        return self.__probs.get(token, 0.0)

    def generate(self,
                 length: int,
                 temperature: float = 1.0) -> list[int]:

        if temperature < 0:
            raise ValueError("Temperature must be non-negative")

        if temperature == 0:
            best = max(self.__probs, key=self.__probs.get)
            return [best] * length

        keys = list(self.__probs.keys())
        values = list(self.__probs.values())

        values = [
            v ** (1 / temperature)
            for v in values
        ]

        return random.choices(
            population=keys,
            weights=values,
            k=length
        )

    def __entropy(self, pfm_dict) -> None:
        H: float = 0.0

        for prob in self.__probs.values():
            h = -math.log2(prob) * prob
            H += h

        pfm_dict["H"] = H
        pfm_dict["H_Max"] = math.log2(len(self.__probs))
        pfm_dict["H_Norm"] = H / pfm_dict["H_Max"]

    @staticmethod
    def __perplexity(pfm_dict) -> None:
        pfm_dict["ppl"] = 2 ** pfm_dict["H"]