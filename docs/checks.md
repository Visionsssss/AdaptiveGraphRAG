# Contributor checks · 贡献者检查

Run the same command as [GitHub Actions](../.github/workflows/checks.yml) from the repository root on Linux x86-64 with Bash and Python 3.10+.

在 Linux x86-64 仓库根目录执行下列命令。需要 Bash 和 Python 3.10 以上版本，只使用标准库。

```bash
./scripts/check.sh
```

Check launcher syntax and execute bits, first-run, desktop, GPU policy and Web tests, three recorded experiments, local links and version labels. Web tests use a temporary loopback listener. No model download or Docker daemon is needed.

脚本检查启动器语法及执行权限、首次启动、桌面入口、设备策略和工作台，复核三组实验数据、本地链接与版本标记。工作台测试临时监听本机回环地址。复核历史记录不等于重新运行推理。

## Optional tests · 可选测试

For KAG planner changes use the pinned image. Skip the pull if cached. The test container runs without networking.

修改 KAG 检索策略时另跑容器测试。第一行需联网，已有镜像可跳过。

```bash
docker compose -f compose.test.yaml pull tests
docker compose -f compose.test.yaml run --rm --no-deps --pull never tests
```

Browser tests write collections and settings. Use a disposable instance. 浏览器测试会写入库和设置，仅使用专门的测试实例。 [Verification / 验证范围](verification.md) · [Web tests / 浏览器说明](web.md)

The [device comparison](acceleration.md) uses two separate instances. Immediately after model warmup, run `EXPECT_DEVICE=gpu WEB_PORT=8765 node tests/device_ui.cjs` to confirm the displayed chat device. Set EXPECT_DEVICE to cpu when testing CPU placement.

[设备对比](acceleration.md)使用两个独立实例。模型预热后执行上面的测试检查「模型配置」中的实际设备。按需修改端口，CPU 模式将 EXPECT_DEVICE 改为 cpu。
