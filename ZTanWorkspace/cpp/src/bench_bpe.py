"""Lexis BPE 改造前后对照。用 mircOpus 直接运行本文件。"""
from array import array
import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

# 放在 ZTanWorkspace 内或单独下载运行均可。
root = next((p for p in Path(__file__).resolve().parents if (p / "cpp/pycpp-bridge.hpp").is_file()),
            Path.home() / "PycharmProjects/Lexis/ZTanWorkspace")
sys.path.insert(0, str(root))
import cpp
from ztan import paths

RUNS = 5
# 原版 PyCpp 实测，各列分别取中位数，保留为改造前的固定参照。
BASE_MS = (361.76, 2003.36, 2362.34)
INPUT_HASH = "91fd857d073eb6a281bcd6fc3abab25ea6cde109f5ef336037843a9dff702188"
OUTPUT_HASH = "182876be8787af35a6e14ac00e6171823399be536382b883402fd1cb9263cd90"


def test_small():
    # 输入、目标词表、期望合并规则、期望输出。原版同频取较大的 pair。
    cases = [
        ([], 260, [], []),
        ([1, -1, 2, -1, 1, -1, 2, -1], 260, [], [1, -1, 2, -1, 1, -1, 2, -1]),
        ([1, 1, 1, -1], 260, [array("i", [1, 1, 256])], [256, 1, -1]),
        ([1, 2] * 4 + [-1], 260, [
            array("i", [1, 2, 256]),
            array("i", [256, 256, 257]),
        ], [257, 257, -1]),
        ([1, 2, 1, 2, -1, 3, 4, 3, 4, -1], 257, [
            array("i", [3, 4, 256]),
        ], [1, 2, 1, 2, -1, 256, 256, -1]),
    ]
    for i, (tokens, target, rules, output) in enumerate(cases, 1):
        model = cpp.BPE(tokens, 256)
        actual = model.train(target), model.get_tokens()
        if actual != (rules, output):
            raise AssertionError(f"Test {i:02d} failed\nExpected: {(rules, output)}\nActual: {actual}")
        print(f"Test {i:02d} passed")


def measure(tokens):
    start = perf_counter()
    model = cpp.BPE(tokens, 256)
    ready = perf_counter()

    merges = model.train(8258)
    end = perf_counter()

    # 校验不计时
    output = model.get_tokens()

    ordered = sorted(
        [
            ((int(merge[0]), int(merge[1])), int(merge[2]))
            for merge in merges
        ],
        key=lambda item: item[1],
    )

    digest = hashlib.sha256(
        repr((ordered, output)).encode()
    ).hexdigest()

    if digest != OUTPUT_HASH:
        raise AssertionError("合并规则或最终 token 序列与原版不一致")
    return (
        (ready - start) * 1000,
        (end - ready) * 1000,
        (end - start) * 1000,
    )


def main():
    test_small()
    if "--quick" in sys.argv:
        return
    tokens = json.loads(paths.BYTE.TRAIN.read_bytes())
    if hashlib.sha256(array("i", tokens)).hexdigest() != INPUT_HASH:
        raise ValueError("训练数据与原版不同，请使用相同的 byte_train.json 再比较。")
    print(f"输入 {len(tokens):,} 项（含边界） · 词表 256 → 8,258")
    measure(tokens)  # 预热一次
    rows = []
    for i in range(RUNS):
        row = measure(tokens)
        rows.append(row)
        print(f"第 {i+1} 轮   初始化 {row[0]:8.2f}   训练 {row[1]:8.2f}   合计 {row[2]:8.2f} ms", flush=True)

    current = tuple(map(median, zip(*rows)))
    print("\n中位数       改造前 ms    当前 ms    耗时变化")
    for label, old, new in zip(("初始化", "训练  ", "合计  "), BASE_MS, current):
        print(f"{label}     {old:9.2f}  {new:9.2f}    {new/old-1:+.1%}")
    change = current[2] / BASE_MS[2] - 1
    status = "波动在 3% 内，建议复测" if abs(change) < 0.03 else ("更快" if change < 0 else "更慢")
    print(f"相对原版 {BASE_MS[2] / current[2]:.2f}×  ·  {status}  ·  合并规则和序列一致")


if __name__ == "__main__":
    main()
