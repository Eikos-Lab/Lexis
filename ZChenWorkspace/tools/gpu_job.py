"""在 Colab VM 的内核里运行，由 ZChenWorkspace/tools/gpu 通过 `colab exec -f` 发过去；不要在本地直接跑。

把新代码包解到 /content/lexis（保留上次留下的 runs/ 和 cache/；--with 带来的文件也解进 runs/）
→ 运行 LEXIS_CMD，输出同时写进 runs/NAME.log → 写下退出码 runs/NAME.exit
→ 把这次新产生的文件打包成 /content/out-NAME.tgz，等 Mac 来取。

跑的过程中每 LEXIS_SYNC_EVERY 秒（默认 600）把本次 run 产生或改过的全部文件打成快照
/content/sync-NAME-<k>.tgz，Mac 那边看到新快照就拉回去：VM 中途被回收，最多丢一个间隔的进度。
任务跑在内核里：内核一直忙，VM 就不会因为闲置被回收。
"""

import os
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path

W = Path("/content/lexis")
KEEP = {"runs", "cache"}  # 跨多次 run 保留：结果、下载的权重等
name = os.environ["LEXIS_NAME"]
cmd = os.environ["LEXIS_CMD"]
sync_every = float(os.environ.get("LEXIS_SYNC_EVERY", "600"))
start = time.time()

W.mkdir(exist_ok=True)
for item in W.iterdir():
    if item.name not in KEEP:
        shutil.rmtree(item) if item.is_dir() else item.unlink()
with tarfile.open("/content/bundle.tgz") as t:
    t.extractall(W, filter="data")
(W / "runs").mkdir(exist_ok=True)


def pack(dest: str) -> bool:
    """把本次 run 开始后产生或改过的 runs/ 下的文件打包；先写临时文件再改名，Mac 不会拿到半个包。"""
    files = [f for f in (W / "runs").rglob("*") if f.is_file() and f.stat().st_mtime >= start - 1]
    if not files:
        return False
    tmp = dest + ".partial"
    with tarfile.open(tmp, "w:gz") as t:
        for f in files:
            t.add(f, arcname=str(f.relative_to(W)))
    os.replace(tmp, dest)
    return True


def sync_loop(stop: threading.Event) -> None:
    k = 0
    while not stop.wait(sync_every):
        try:
            if pack(f"/content/sync-{name}-{k + 1}.tgz"):
                k += 1
                Path(f"/content/sync-{name}-{k - 1}.tgz").unlink(missing_ok=True)
        except (OSError, tarfile.TarError) as e:  # 同步失败不影响训练本身
            print(f"[lexis] 同步快照失败：{e}", flush=True)


stop = threading.Event()
threading.Thread(target=sync_loop, args=(stop,), daemon=True).start()

env = dict(os.environ, PYTHONPATH=str(W / "ZChenWorkspace" / "src"), PYTHONUNBUFFERED="1")
with open(W / "runs" / f"{name}.log", "w") as log:
    proc = subprocess.Popen(cmd, shell=True, executable="/bin/bash", cwd=W, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)  # fmt: skip
    for line in proc.stdout:
        print(line, end="", flush=True)
        log.write(line)
        log.flush()
    rc = proc.wait()
stop.set()
(W / "runs" / f"{name}.exit").write_text(f"{rc}\n")
pack(f"/content/out-{name}.tgz")
