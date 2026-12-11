from collections import Counter

class BPE:
    @staticmethod
    def pair_frequency(tokens: list[int]) -> dict[tuple[int, int], int]:
        pairs: dict[tuple[int, int], int] = {}
        for i in range(len(tokens) - 1):
            pair = (tokens[i], tokens[i + 1])
            pairs[pair] = pairs.get(pair, 0) + 1
        return pairs

    @staticmethod
    def corpus_pair_frequency(
            documents: list[list[int]]
    ) -> dict[tuple[int, int], int]:
        c: Counter = Counter()

        for d in documents:
            c.update(BPE.pair_frequency(d))

        return dict(c)

    @staticmethod
    def merge(
            tokens: list[int],
            pair: tuple[int, int],
            new_id: int
    ) -> list[int]:

        result: list[int] = []
        i = 0

        while i < len(tokens):
            if i + 1 < len(tokens) and pair == (tokens[i], tokens[i + 1]):
                result.append(new_id)
                i += 2
            else:
                result.append(tokens[i])
                i += 1

        return result

    @staticmethod
    def train(
            documents: list[list[int]],
            vocab_size: int,
            target_vocab_size: int
    ) -> dict[tuple[int, int], int]:
        pair_fre = BPE.corpus_pair_frequency(documents)
        result: dict[tuple[int, int], int] = {}

        while vocab_size < target_vocab_size:
            if not pair_fre:
                break
            max_fre_pair = min(
                pair_fre,
                key=lambda x: (-pair_fre[x], x)
            )
            if pair_fre[max_fre_pair] < 2:
                break
            new_id = vocab_size
            documents = [
                BPE.merge(d, max_fre_pair, new_id)
                for d in documents
            ]
            vocab_size += 1
            result[max_fre_pair] = new_id
            pair_fre = BPE.corpus_pair_frequency(documents)
        return result

    @staticmethod
    def encode(
            tokens: list[int],
            merges: dict[tuple[int, int], int]
    ) -> list[int]:

        for pair, new_id in merges.items():
            tokens = BPE.merge(tokens, pair, new_id)

        return tokens

    @staticmethod
    def decode(
            tokens: list[int],
            merges: dict[tuple[int, int], int]
    ) -> list[int]:

        if len(merges) == 0: return tokens

        for k, v in reversed(merges.items()):
            result: list[int] = []
            for t in tokens:
                if t != v:
                    result.append(t)
                else:
                    result.extend(k)
            tokens = result

        return tokens

if __name__ == "__main__":
    documents = [
        [0, 1, 0, 1],
        [0, 1, 2]
    ]

    merges = BPE.train(documents, 3, 4)

    assert merges == {
        (0, 1): 3
    }

    assert BPE.encode(documents[0], merges) == [3, 3]
    assert BPE.encode(documents[1], merges) == [3, 2]

    # 验证原始数据没有被修改
    assert documents == [
        [0, 1, 0, 1],
        [0, 1, 2]
    ]
    assert BPE.train(
        [[0, 1], [0, 1], [0, 1]], 2, 4
    ) == {(0, 1): 2}





