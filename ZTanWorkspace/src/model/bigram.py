import math
import random
import time
from collections import defaultdict, Counter
from itertools import pairwise

from src.text.pretokenizer import BOUNDARY


class Bigram:
    def __init__(self):
        self.counts: defaultdict[int, Counter[int]] = defaultdict(Counter)
        self.totals: dict[int, int] = {}
        self.conditional_entropy: float = 0.0
        self.ppl: float = 0.0

    def train(self, tokens: list[int], *, print_training_time: bool = False) -> None:
        start = time.perf_counter()
        for x, y in pairwise(tokens):
            if x == BOUNDARY or y == BOUNDARY:
                continue
            self.counts[x][y] += 1
        # 避免再次通过 self.counts[i] 查找对应的对象。
        self.totals = {
            k: counter.total()
            for k, counter in self.counts.items()
        }
        elapsed = time.perf_counter() - start
        if print_training_time:
            print(f"Bigram 训练耗时: {elapsed:.4f} s")

        self.conditional_entropy = self.__conditional_entropy()
        self.ppl = 2 ** self.conditional_entropy

    def predict(self, current: int, target: int) -> float:
        count = self.counts.get(current)
        if count is None:
            return 0.0
        return count[target] / self.totals[current]

    # 一阶马尔可夫链（First-order Markov Chain）
    def generate(
            self,
            start: int,
            length: int,
            temperature: float = 1.0
    ) -> list[int]:
        results: list[int] = []
        for _ in range(length):
            if temperature != 0:
                counter = self.counts.get(start)
                if not counter:
                    break
                start = random.choices(
                    population = list(counter),
                    weights = [w ** (1 / temperature) for w in counter.values()],
                    k = 1
                )[0]
                results.append(start)
            else:
                counter = self.counts.get(start)
                if not counter:
                    break
                start = max(counter)
                results.append(start)

        return results

    def __conditional_entropy(self) -> float:
        H: float = 0.0
        N = sum(self.totals.values())
        for t, count in self.counts.items():
            single_H: float = 0.0
            total = self.totals[t]
            for count_next in count.values():
                t_next_prob = count_next / total
                single_H += -math.log2(t_next_prob) * t_next_prob
            H += (self.totals[t] / N) * single_H
        return H

if __name__ == "__main__":
    tokens = [1, 2, 1, 2, 1, 3, -1, 3, 2]

    model = Bigram()
    model.train(tokens)

    print(model.generate(1, 10, 1))