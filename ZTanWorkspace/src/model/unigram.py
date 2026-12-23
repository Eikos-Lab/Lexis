import math
import random
from collections import Counter

from src.text.pretokenizer import BOUNDARY


class Unigram:
    def __init__(self, tokens):
        self.tokens: list[int] = [
            t for t in tokens
            if t != BOUNDARY
        ]
        self.probs: dict[int, float] = {}
        self.H: float = 0.0
        self.H_Max: float = 0.0
        self.H_Norm: float = 0.0
        self.ppl = 0.0

        self.train()
        self.entropy()
        self.perplexity()

    def train(self) -> None:
        frequency = Counter(self.tokens)

        total = frequency.total()
        for k, v in frequency.items():
            self.probs[k] = v / total

    def predict(self, token: int) -> float:
        return self.probs.get(token, 0.0)

    def generate(self,
                 length: int,
                 temperature: float = 1.0) -> list[int]:

        if temperature < 0:
            raise ValueError("Temperature must be non-negative")

        if temperature == 0:
            best = max(self.probs, key=self.probs.get)
            return [best] * length

        keys = list(self.probs.keys())
        values = list(self.probs.values())

        values = [
            v ** (1 / temperature)
            for v in values
        ]

        return random.choices(
            population=keys,
            weights=values,
            k=length
        )

    def entropy(self) -> None:
        H: float = 0.0
        token_type_num = len(self.probs)
        average_rate = 1 / token_type_num

        for prob in self.probs.values():
            h = -math.log2(prob) * prob
            H += h

        self.H = H
        self.H_Max = math.log2(len(self.probs))
        self.H_Norm = H / self.H_Max

    def perplexity(self) -> None:
        self.ppl = 2 ** self.H