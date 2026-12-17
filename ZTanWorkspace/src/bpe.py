if __package__ and "." in __package__:
    from .. import cpp
else:
    import cpp


class BPE:
    BOUNDARY = -1

    @staticmethod
    def pair_frequency(tokens_dict: dict[int, int]) -> dict[tuple[int, int], list[int]]:
        token_pairs: dict[tuple[int, int], list[int]] = {}
        for i in range(len(tokens_dict) - 1):
            if tokens_dict[i + 1] == BPE.BOUNDARY or tokens_dict[i] == BPE.BOUNDARY:
                continue
            pair: tuple[int, int] = (tokens_dict[i], tokens_dict[i + 1])

            if pair in token_pairs:
                token_pairs[pair].append(i)
            else:
                token_pairs[pair] = [i]

        return token_pairs

    @staticmethod
    def merge(
            pair: tuple[int, int],
            tokens: dict[int, int],
            new_id: int,
            token_pairs: dict[tuple[int, int], list[int]]
    ) -> tuple[dict[int, int], dict[tuple[int, int], list[int]]]:

        # Python 练习版。保留节点 key，只更新合并位置左右两边的 pair。
        keys = list(tokens)
        before = dict(zip(keys[1:], keys))
        after = dict(zip(keys, keys[1:]))

        def remove_position(old_pair, index):
            positions = token_pairs[old_pair]
            positions.remove(index)
            if not positions:
                del token_pairs[old_pair]

        for i in sorted(token_pairs[pair]):
            if i not in tokens:  # 重叠的 pair，前一轮已经合并了它的左节点
                continue
            j = after[i]
            left = before.get(i)
            right = after.get(j)
            if left is not None and tokens[left] != BPE.BOUNDARY:
                remove_position((tokens[left], tokens[i]), left)
                token_pairs.setdefault((tokens[left], new_id), []).append(left)
            if right is not None:
                before[right] = i
                if tokens[right] != BPE.BOUNDARY:
                    remove_position((tokens[j], tokens[right]), j)
                    token_pairs.setdefault((new_id, tokens[right]), []).append(i)
            remove_position(pair, i)
            tokens[i] = new_id
            del tokens[j]

        return tokens, token_pairs

    @staticmethod
    def train_python(
            document: dict[int, int],
            vocab_size: int,
            target_vocab_size: int
    ) -> dict[tuple[int, int], int]:
        document = document.copy()
        pair_freq = BPE.pair_frequency(document)
        result: dict[tuple[int, int], int] = {}

        while vocab_size < target_vocab_size:
            if not pair_freq:
                break
            max_fre_pair = min(
                pair_freq,
                key=lambda x: (-len(pair_freq[x]), x)
            )
            if len(pair_freq[max_fre_pair]) < 2:
                break
            new_id = vocab_size
            document, pair_freq = BPE.merge(max_fre_pair, document, new_id, pair_freq)
            vocab_size += 1
            result[max_fre_pair] = new_id
        return result

    @staticmethod
    def train(
            documents: list[list[int]] | dict[int, int],
            vocab_size: int,
            target_vocab_size: int
    ) -> dict[tuple[int, int], int]:
        if isinstance(documents, dict):
            tokens = [documents[i] for i in range(len(documents))]
        else:
            tokens = []
            for document in documents:
                tokens.extend(document)
                tokens.append(BPE.BOUNDARY)
        merges = cpp.BPE(tokens).train(vocab_size, target_vocab_size)
        return dict(BPE.by_rank(merges))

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
