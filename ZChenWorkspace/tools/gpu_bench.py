"""看看抢到的机器：显卡、显存、CPU、内存、硬盘，再测一下矩阵乘的速度。

    ZChenWorkspace/tools/gpu run python ZChenWorkspace/tools/gpu_bench.py

结果打印在终端里，同时写进 runs/bench.txt 带回 Mac。
"""

import os
import shutil
import subprocess
import time
from pathlib import Path

import torch


def cpu_model() -> str:
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return "?"


def ram_gib() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemTotal"):
            return int(line.split()[1]) / 2**20  # kB → GiB
    return 0.0


def tflops(dtype: torch.dtype, n: int = 8192, iters: int = 10) -> float:
    a = torch.randn(n, n, device="cuda", dtype=dtype)
    for _ in range(3):
        a @ a
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters):
        a @ a
    torch.cuda.synchronize()
    return 2 * n**3 * iters / (time.perf_counter() - t0) / 1e12


assert torch.cuda.is_available(), "没有 GPU"
gpu = torch.cuda.get_device_properties(0)
free, total = torch.cuda.mem_get_info()
driver = subprocess.run(
    ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
    check=False, capture_output=True, text=True,
).stdout.strip()  # fmt: skip
disk = shutil.disk_usage("/content")
half = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

lines = [
    f"GPU    {gpu.name}（{torch.cuda.device_count()} 张）",
    f"显存   {total / 2**30:.1f} GiB，空闲 {free / 2**30:.1f} GiB",
    (
        f"架构   sm_{gpu.major}{gpu.minor}，{gpu.multi_processor_count} 个 SM；"
        f"驱动 {driver}，CUDA {torch.version.cuda}，torch {torch.__version__}"
    ),
    f"CPU    {cpu_model()}，{os.cpu_count()} 个逻辑核",
    f"内存   {ram_gib():.1f} GiB",
    f"硬盘   /content 共 {disk.total / 2**30:.0f} GiB，剩 {disk.free / 2**30:.0f} GiB",
    (
        f"算力   fp32 {tflops(torch.float32):.1f} TFLOP/s，"
        f"{str(half).removeprefix('torch.')} {tflops(half):.1f} TFLOP/s"
    ),
    f"语料   随代码包上来了 {len(list(Path('data/clean').glob('*.txt')))} 部清洗后的剧本",
]
print("\n".join(lines))
Path("runs").mkdir(exist_ok=True)
Path("runs/bench.txt").write_text("\n".join(lines) + "\n")
