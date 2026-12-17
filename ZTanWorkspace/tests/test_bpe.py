"""从仓库根目录运行 python -m unittest discover -s ZTanWorkspace/tests 。"""
import random
import unittest
from collections import Counter
from types import SimpleNamespace

from ZTanWorkspace import cpp
from ZTanWorkspace.src.bpe import BPE
from ZTanWorkspace.src.tokenizer import BPETokenizer


def apply_merges(tokens, items):
    for pair, new_id in items:
        result = []
        i = 0
        while i < len(tokens):
            if tuple(tokens[i:i + 2]) == pair:
                result.append(new_id)
                i += 2
            else:
                result.append(tokens[i])
                i += 1
        tokens = result
    return tokens


def expand(tokens, items):
    for pair, new_id in reversed(items):
        tokens = [x for t in tokens for x in (pair if t == new_id else (t,))]
    return tokens


def reference(documents, vocab_size, target):
    # 逐文档重算，作为增量更新的独立参照。
    merges = []
    for new_id in range(vocab_size, target):
        counts = Counter(p for d in documents for p in zip(d, d[1:]))
        if not counts or max(counts.values()) < 2:
            break
        pair = min(counts, key=lambda p: (-counts[p], p))
        merges.append((pair, new_id))
        documents = [apply_merges(d, merges[-1:]) for d in documents]
    return merges


class TestBPE(unittest.TestCase):
    def check_documents(self, docs, size=3, target=12):
        expected = reference(docs, size, target)
        merges = BPE.train(docs, size, target)
        tokens = [x for d in docs for x in [*d, BPE.BOUNDARY]]
        indexed = dict(enumerate(tokens))
        self.assertEqual(list(merges.items()), expected, docs)
        self.assertEqual(list(BPE.train_python(indexed, size, target).items()), expected, docs)
        self.assertEqual(list(BPE.train(indexed, size, target).items()), expected, docs)
        for d in docs:
            original = d.copy()
            encoded = BPE.encode(d, merges)
            self.assertEqual(d, original)
            self.assertEqual(encoded, apply_merges(d, expected))
            self.assertEqual(BPE.decode(encoded, merges), original)
        return merges

    def test_rank_and_map_order(self):
        docs = [[0, 2, 2], [0, 2, 2], [2, 2]]
        merges = self.check_documents(docs, 3, 5)
        self.assertEqual(list(merges.items()), [((2, 2), 3), ((0, 3), 4)])
        raw = cpp.BPE([0, 2, 2, -1, 0, 2, 2, -1, 2, 2]).train(3, 5)
        wrong = list(raw.items())
        self.assertEqual(wrong, [((0, 3), 4), ((2, 2), 3)])
        self.assertEqual(apply_merges(docs[0], wrong), [0, 3])
        self.assertEqual(expand([4], wrong), [0, 3])
        for table in (raw, merges):
            self.assertEqual(BPE.encode(docs[0], table), [4])
            self.assertEqual(BPE.decode([4], table), docs[0])
        corpus = SimpleNamespace(tops=[('a', 2), ('b', 0), ('c', 6)],
                                 texts={'x': 'acc', 'y': 'acc', 'z': 'cc'})
        tokenizer = BPETokenizer.from_corpus(corpus, 5)
        self.assertEqual(tokenizer.encode('acc'), [4])
        self.assertEqual(tokenizer.decode([4]), 'acc')

    def test_boundaries_overlap_ties_and_stop(self):
        for docs in ([], [[], []], [[0], [1], [0], [1]], [[0, 1, 2]]):
            self.assertEqual(self.check_documents(docs), {})
        self.assertEqual(self.check_documents([[1, 1, 1]]), {(1, 1): 3})
        self.assertEqual(self.check_documents([[2, 1]] * 2 + [[0, 1]] * 2, 3, 4), {(0, 1): 3})
        self.assertEqual(self.check_documents([[1] * 10], 3, 3), {})
        self.assertEqual(cpp.Linklist([9, 1, 2]).max(), 9)

    def test_small_random_documents(self):
        rng = random.Random(17)
        for _ in range(200):
            self.check_documents([[rng.randrange(3) for _ in range(rng.randrange(16))]
                                  for _ in range(rng.randrange(7))])
