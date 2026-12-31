# 首次公开前检查

当前为本地候选快照。尚未对外发布。

## 已整理

- [本地 OCR](ocr.md) 依赖按哈希锁定，不分发二进制包。发布前复核模型与第三方许可。首次上传后再按[备用更新分支计划](post-upload.md)安排五项增强。

- [三种文件自动抽取与问答](museum-verification.md)覆盖 Markdown、文字 PDF 与含表格的 Word .docx。

- [独立部署与空库实测](verification.md)已覆盖 CLI 运维演示、三道真实模型问答和隔离检查。

- 十个运行文件、独立测试配置、测试代码和参数示例。未引入历史部署脚本、环境文件或服务数据。
- 两套虚构语料、18 道题、逐题指标与有向边。只保留最新 P0-C 对照所需的 P0-B 基线和七组消融记录。
- [Apache-2.0](../LICENSE) 许可文本、[来源说明](../NOTICE)和修改标记。上游文件包括 kag_model_hybrid_executor.py、kag_static_pipeline.py、knowledge_unit_extractor.py、open_spg_reporter.py、self_cognition_pipeline.py 及 kag_thinker.yaml。

## 公开前仍需确认

- 核对拟发布名称、权利人、原创部分与演示数据的授权，以及对应上游版本的许可和 NOTICE 义务。现有来源说明不能代替完整审计。
- 从另一台机器验证镜像和模型的获取流程。按[工作台指南](web.md)复测浏览器流程，另测长文档抽取和应用发布流程。
- 对最终纳入版本控制的文件重新扫描密钥和个人信息，复核 Git 历史及远端可见性。只发布此独立仓库。
- 若要宣称可重跑全部实验，先提供脱离历史应用记录的基线和消融运行器。当前支持离线证据复核。
