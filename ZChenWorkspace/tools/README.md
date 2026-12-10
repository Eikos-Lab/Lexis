# tools

## GPU（Colab）

从仓库根目录运行以下命令。首次使用时执行

```bash
uv tool install google-colab-cli
colab sessions              # 第一次会打开浏览器登录；凭据存在钥匙串里，所有终端通用
ZChenWorkspace/tools/gpu selftest          # 真机自检：抢卡、跑基准、取回、ssh、VS Code 用的连接、还卡
```

日常就像租一台机器，全程只有一台叫 `lexis` 的 VM：

```bash
ZChenWorkspace/tools/gpu up                # 抢一张卡留着：先 L4，抢不到回落 T4
ZChenWorkspace/tools/gpu up G4             # 先抢 G4，抢不到依次回落 A100 → L4 → T4
ZChenWorkspace/tools/gpu up G4 L4          # 同上，但最低只接受 L4；只要某一种就写两遍，如 up A100 A100
ZChenWorkspace/tools/gpu run python -m lexis.xxx ...   # 同步最新代码 → 在那张卡上跑 → 结果拉回 runs/；可以反复 run
ZChenWorkspace/tools/gpu shell             # 进那台机器的终端，随手试东西
ZChenWorkspace/tools/gpu status            # 租着什么卡、开了多久、compute units 余额
ZChenWorkspace/tools/gpu down              # 还卡

ZChenWorkspace/tools/gpu once G4 L4 python -m lexis.xxx ...  # 夜场：抢卡 + 跑 + 取回 + 还卡（型号可省略）
ZChenWorkspace/tools/gpu pull              # 连接断了之后：看进度，跑完了就取回
```

- 型号从高到低：H100 > G4 > A100 > L4 > T4。每轮从你要的型号开始往下各申请一次，第一张成功的就用；没资格的划掉，没货或服务器忙的下一轮再试。T4 不支持 bf16。
- 任务在 VM 上的仓库根目录运行，`PYTHONPATH=ZChenWorkspace/src`，用 Colab 自带的 torch；要带回来的东西写进 `runs/`。代码里设备这样选：有 CUDA 用 `cuda`，否则 `mps`。
- 你的 Google AI Pro 带的是 Colab Pro 这一档：每月 200 compute units，**没有后台执行**。跑任务时 Mac 必须醒着、连着（脚本会拦住闲置睡眠，夜里跑请插电、别合盖）；连接一断，VM 可能很快被回收。
- 所以训练代码要定期把检查点写进 `runs/<任务名>/`（先写临时文件再 `os.replace`，免得同步到半个文件）。`run` 跑的过程中每 10 分钟把 VM 上新写的东西同步回 Mac；VM 没了就从 Mac 上的检查点续训：

  ```bash
  ZChenWorkspace/tools/gpu run --with runs/hamlet python -m lexis.train ... --resume runs/hamlet/ckpt.pt
  ```

- 卡租着就一直计费，不跑任务也一样，而且闲置太久会被回收：用完记得 `ZChenWorkspace/tools/gpu down`；`ZChenWorkspace/tools/gpu status` 看开了多久、还剩多少 compute units。

**在 VS Code 里连上去**（像以前选 Colab kernel 那样）：运行一次 `ZChenWorkspace/tools/gpu vscode`，它会生成专用密钥、在 `~/.ssh/config` 里加上 `colab-lexis`。目录调整前配过连接的同事，再运行一次这条命令即可更新脚本路径。
之后先 `ZChenWorkspace/tools/gpu up`，再在 VS Code 里装 Remote - SSH 扩展 → Connect to Host → `colab-lexis` → 打开 `/content/lexis`。
卡还掉之后连接会被拒绝，不会为了重连偷偷开新机器。VM 上改的文件 down 之后就没了：正式代码在 Mac 上改，`run` 会同步过去。

