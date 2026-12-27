import json
from itertools import chain

from pathlib import Path

from src.text.pretokenizer import BOUNDARY


class ByteTokenizer:
    @staticmethod
    def encode_pre(tokens_pre: list[list[str]] | Path, *, path: Path = None) -> list[int]:
        if isinstance(tokens_pre, Path):
            with open(tokens_pre, "r") as file:
                tokens_pre: list[list[str]] = json.load(file)
        tokens: list[int] = []
        for s in chain.from_iterable(tokens_pre):
            tokens.extend(ByteTokenizer.encode(s))
            tokens.append(BOUNDARY)
        if path:
            with open(path, "w") as file:
                json.dump(tokens, file)
        return tokens

    @staticmethod
    def encode(sentence: str) -> bytes:
        return sentence.encode(encoding="utf-8", errors="replace")

    @staticmethod
    def decode(list_or_path: Path | list[int]) -> str:
        if isinstance(list_or_path, Path):
            with open(list_or_path, "r") as file:
                encoded_list: list[int] = json.load(file)
        else:
            encoded_list = list_or_path
        encoded_list: bytes = bytes([x for x in encoded_list if x != BOUNDARY])
        return encoded_list.decode(encoding="utf-8", errors="replace")

# class CharacterTokenizer:
#     def __init__(self, encoder: dict[str, int]) -> None:
#         self.encoder: dict[str, int] = encoder.copy()
#         self.decoder: dict[int, str] = {}
#         for k, v in self.encoder.items():
#             self.decoder[v] = k
#
#     @classmethod
#     def from_json(cls, load_path: str | Path = paths.DATA / "tokenized/char/char.json"):
#         with open(load_path, "r", encoding="utf-8") as file:
#             data = json.load(file)
#         return cls(data["encoder"])
#
#     @classmethod
#     def from_corpus(cls, corpus: Corpus):
#         encoder: dict[str, int] = {}
#         for i, (char, freq) in enumerate(corpus.tops):
#             encoder[char] = i
#         return cls(encoder)
#
#     def encode(self, text: str) -> list[int]:
#         return [self.encoder[c] for c in text]
#
#     def decode(self, tokens: list[int]) -> str:
#         return "".join(self.decoder[t] for t in tokens)
#
#     def save(self, save_path: str | Path = paths.DATA / "tokenized/char/char.json") -> None:
#         save_path = Path(save_path)
#         save_path.parent.mkdir(exist_ok=True, parents=True)
#         data = {
#             "encoder": self.encoder
#         }
#         with open(save_path, "w", encoding="utf-8") as file:
#             json.dump(data, file, ensure_ascii=False, indent=4)


# class BPETokenizer:
#     def __init__(
#             self,
#             char_tokenizer: CharacterTokenizer,
#             merges: dict[tuple[int, int], int]
#     ) -> None:
#         self.char_tokenizer = char_tokenizer
#         self.merges = merges.copy()
#         self.vk_merges: dict[int, tuple[int, int]] = {}
#         self.cache: dict[int, str] = self.char_tokenizer.decoder.copy()
#         for k, v in self.merges.items():
#             self.vk_merges[v] = k
#
#     def encode(self, text: str) -> list[int]:
#         return BPE.encode(self.char_tokenizer.encode(text), self.merges)
#
#     def decode(self, tokens: list[int]) -> str:
#         return "".join(self.vocabulary(t) for t in tokens)
#
#     def vocab_size(self) -> int:
#         return len(self.char_tokenizer.encoder) + len(self.merges)
#
#     def vocabularies(self) -> dict[int, str]:
#         flat_merges: dict[int, str] = self.char_tokenizer.decoder.copy()
#         for k in self.vk_merges:
#             flat_merges[k] = self.vocabulary(k)
#         return flat_merges
#
#     def vocabulary(self, k: int) -> str:
#         if k not in self.cache:
#             a, b = self.vk_merges[k]
#             self.cache[k] = self.vocabulary(a) + self.vocabulary(b)
#
#         return self.cache[k]
#
#     @classmethod
#     def from_corpus(
#             cls,
#             corpus: Corpus,
#             target_vocab_size: int
#     ):
#         character_tokenizer = CharacterTokenizer.from_corpus(corpus)
#
#         documents = [character_tokenizer.encode(text) for text in corpus.texts.values()]
#         merges = BPE.train(
#             documents,
#             len(character_tokenizer.encoder),
#             target_vocab_size
#         )
#         return cls(character_tokenizer, merges)


# if __name__ == "__main__":

