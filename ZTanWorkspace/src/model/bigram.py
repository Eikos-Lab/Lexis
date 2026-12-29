import math
import random
import time
from collections import defaultdict, Counter
from itertools import pairwise
from collections.abc import Sequence

import msgpack

from src.model.unigram import Unigram
from src.text.pretokenizer import BOUNDARY
from ztan import paths


class Bigram:
    def __init__(self, unigram_model: Unigram):
        self.__counts: defaultdict[int, Counter[int]] = defaultdict(Counter)
        self.__totals: dict[int, int] = {}
        self.__lam: float = 0.1 # 模型超参数
        self.__unigram_model = unigram_model

    def train(self, tokens, *, print_training_time: bool = False) -> None:
        if tokens is None:
            tokens: list[int] = msgpack.unpackb(paths.FINAL.TRAIN_TOKENS_PLAIN.read_bytes())
        start = time.perf_counter()
        for x, y in pairwise(tokens):
            if x == BOUNDARY or y == BOUNDARY:
                continue
            self.__counts[x][y] += 1
        # 避免再次通过 self.counts[i] 查找对应的对象。
        self.__totals = {
            k: counter.total()
            for k, counter in self.__counts.items()
        }
        elapsed = time.perf_counter() - start
        if print_training_time:
            print(f"Bigram 训练耗时: {elapsed:.4f} s")

    @property
    def lam(self) -> float:
        return self.__lam

    def get_count(self):
        return self.__counts
    def get_total(self):
        return self.__totals

    def predict(self, context: Sequence[int], token: int) -> float:
        # 用一元线性插值为二元兜底
        unigram_predict = self.__unigram_model.predict(context, token)
        if not context:
            return unigram_predict
        last_token = context[-1]
        count = self.__counts.get(last_token)
        if not count:
            return unigram_predict
        bigram_predict = count.get(token, 0) / self.__totals[last_token]
        return self.__lam * bigram_predict + (1.0 - self.__lam) * unigram_predict

    # 一阶马尔可夫链（First-order Markov Chain）
    def generate(
            self,
            start: int,
            length: int,
            temperature: float = 1.0
    ) -> list[int]:
        if temperature < 0.0: return []
        results: list[int] = []
        for _ in range(length):
            if temperature != 0:
                counter = self.__counts.get(start)
                if not counter:
                    break
                start = random.choices(
                    population = list(counter),
                    weights = [w ** (1 / temperature) for w in counter.values()],
                    k = 1
                )[0]
                results.append(start)
            else:
                counter = self.__counts.get(start)
                if not counter:
                    break
                start = max(counter, key=counter.get)
                results.append(start)

        return results