import math
import random
import time
from collections import defaultdict, Counter
from itertools import pairwise

import msgpack

from src.text.pretokenizer import BOUNDARY
from ztan import paths


class Bigram:
    def __init__(self):
        self.__counts: defaultdict[int, Counter[int]] = defaultdict(Counter)
        self.__totals: dict[int, int] = {}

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

    def performance(self) -> dict[str, str]:
        pfm_dict: dict[str, str] = {}
        self.__conditional_entropy(pfm_dict)
        self.__perplexity(pfm_dict)
        return pfm_dict

    def predict(self, current: int, target: int) -> float:
        count = self.__counts.get(current)
        if count is None:
            return 0.0
        return count[target] / self.__totals[current]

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

    def __conditional_entropy(self, pfm_dict):
        H: float = 0.0
        N = sum(self.__totals.values())
        for t, count in self.__counts.items():
            single_H: float = 0.0
            total = self.__totals[t]
            for count_next in count.values():
                t_next_prob = count_next / total
                single_H += -math.log2(t_next_prob) * t_next_prob
            H += (self.__totals[t] / N) * single_H

        pfm_dict["H"] = H

    @staticmethod
    def __perplexity(pfm_dict) -> None:
        pfm_dict["ppl"] = 2 ** pfm_dict["H"]