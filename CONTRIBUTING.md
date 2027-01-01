# Contributing

Describe the retrieval failure or performance question, add a minimal synthetic case, and run the checks in [the contributor guide](docs/checks.md). For a planner change, include the expected directed edges, the selected branch and a negative example. Explain any changes to the recorded results separately from code changes.

Keep credentials, raw conversations, model logs, local deployment files and real personnel data out of patches. Preserve upstream headers and identify modified upstream files. Report the exact image digest and test scope with results.

English and Chinese are welcome. Check for duplicates, branch from main and run `./scripts/check.sh`. Update both language sections for behavior changes. Include skipped checks in your PR.

## 参与开发

欢迎使用中文或英文。先查找类似问题。首次运行遇到困难请选择安装反馈，其他可复现问题请选择缺陷报告，功能建议请说明使用场景。

1. 从 main 创建独立分支，使用虚构数据复现问题并补充回归测试。
2. 修改检索时列出预期分支、有向关系和证据不足的反例。实验数据变化请单独解释。
3. 运行[离线检查](docs/checks.md)，说明额外测试的镜像摘要、测试范围及跳过项。行为变化请同步更新中英文说明。
4. 保留上游声明并标注修改过的文件。请勿提交凭据、私人文件、原始日志或真实身份信息。参阅[安全说明](SECURITY.md)。
