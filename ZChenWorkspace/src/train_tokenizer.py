"""
训练 BasicTokenizer,存进 runs/tokenizer/,读回核对,报告三份数据的压缩率。
"""

from corpus import ROOT, documents
from tokenizer import BasicTokenizer

VOCAB_SIZE = 2048

prefix = ROOT / "runs" / "tokenizer" / f"basic-{VOCAB_SIZE}"
prefix.parent.mkdir(parents=True, exist_ok=True)

tok = BasicTokenizer()
tok.train("".join(documents("train")), VOCAB_SIZE, verbose=False)
tok.save(prefix)

loaded = BasicTokenizer()
loaded.load(f"{prefix}.model")
assert loaded.merges == tok.merges and loaded.vocab == tok.vocab

for part in ("train", "val", "test"):
    text = "".join(documents(part))
    ids = loaded.encode(text)
    assert loaded.decode(ids) == text
    print(f"{part:5}  {len(text.encode('utf-8')) / len(ids):.2f}x")
