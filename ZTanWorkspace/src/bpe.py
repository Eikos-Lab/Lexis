"""Pure Python incremental BPE. No native extension required."""
from itertools import chain

Pair = tuple[int, int]
Positions = dict[Pair, set[int]]


class BPE:
    BOUNDARY = -1

    @staticmethod
    def pair_frequency(tokens_dict: dict[int, int]) -> Positions:
        pairs: Positions = {}
        prev = None
        for i in sorted(tokens_dict):
            if prev is not None:
                pair = tokens_dict[prev], tokens_dict[i]
                if BPE.BOUNDARY not in pair:
                    pairs.setdefault(pair, set()).add(prev)
            prev = i
        return pairs

    @staticmethod
    def merge(pair: Pair, tokens: dict[int, int], new_id: int,
              token_pairs: Positions, *, before=None, after=None):
        if before is None or after is None:
            keys = sorted(tokens)
            before = dict(zip(keys[1:], keys))
            after = dict(zip(keys, keys[1:]))

        def remove_position(old_pair, key):
            positions = token_pairs.get(old_pair)
            if positions is None:
                return
            positions.discard(key)
            if not positions:
                del token_pairs[old_pair]

        # Ascending original positions ensure left-to-right overlapping merges.
        for i in sorted(token_pairs.pop(pair)):
            if i not in tokens:
                continue
            j = after.get(i)
            if j is None or (tokens[i], tokens[j]) != pair:
                continue
            left, right = before.get(i), after.get(j)
            if left is not None and tokens[left] != BPE.BOUNDARY:
                remove_position((tokens[left], tokens[i]), left)
                token_pairs.setdefault((tokens[left], new_id), set()).add(left)
            if right is not None and tokens[right] != BPE.BOUNDARY:
                remove_position((tokens[j], tokens[right]), j)
                token_pairs.setdefault((new_id, tokens[right]), set()).add(i)
            if right is None:
                del after[i]
            else:
                after[i] = right
                before[right] = i
            del before[j]
            after.pop(j, None)
            tokens[i] = new_id
            del tokens[j]
        return tokens, token_pairs

    @staticmethod
    def train_python(document: dict[int, int], vocab_size: int,
                     target_vocab_size: int) -> dict[Pair, int]:
        return BPE._train(document.copy(), vocab_size, target_vocab_size)

    @staticmethod
    def train(documents: list[list[int]] | dict[int, int], vocab_size: int,
              target_vocab_size: int) -> dict[Pair, int]:
        if isinstance(documents, dict):
            return BPE.train_python(documents, vocab_size, target_vocab_size)
        stream = chain.from_iterable(chain(doc, (BPE.BOUNDARY,)) for doc in documents)
        return BPE._train(dict(enumerate(stream)), vocab_size, target_vocab_size)

    @staticmethod
    def _train(tokens, vocab_size, target_vocab_size):
        pairs = BPE.pair_frequency(tokens)
        keys = sorted(tokens)
        before = dict(zip(keys[1:], keys))
        after = dict(zip(keys, keys[1:]))
        del keys
        rules = {}
        for new_id in range(vocab_size, target_vocab_size):
            if not pairs:
                break
            best = min(pairs, key=lambda p: (-len(pairs[p]), p))
            if len(pairs[best]) < 2:
                break
            BPE.merge(best, tokens, new_id, pairs, before=before, after=after)
            rules[best] = new_id
        return rules

    @staticmethod
    def by_rank(merges: dict[tuple[int, int], int]):
        # std::map 按 pair 排序，训练顺序由连续分配的新 ID 决定。
        return sorted(merges.items(), key=lambda item: item[1])

    @staticmethod
    def encode(
            tokens: list[int],
            merges: dict[tuple[int, int], int]
    ) -> list[int]:

        tokens = tokens.copy()
        for k, v in BPE.by_rank(merges):
            i = 0
            while i + 1 < len(tokens):
                if k == (tokens[i], tokens[i + 1]):
                    tokens[i] = v
                    tokens.pop(i + 1)
                i += 1

        return tokens

    @staticmethod
    def decode(
            tokens: list[int],
            merges: dict[tuple[int, int], int]
    ) -> list[int]:

        if len(merges) == 0: return tokens

        for k, v in reversed(BPE.by_rank(merges)):
            result: list[int] = []
            for t in tokens:
                if t != v:
                    result.append(t)
                else:
                    result.extend(k)
            tokens = result

        return tokens
