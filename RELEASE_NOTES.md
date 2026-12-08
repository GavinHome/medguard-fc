# MedGuard-FC v0.1.0

首个正式研究发布版本：中文医疗工具调用场景的分级故障恢复与安全刹车评测/训练原型。

在线论文阅读：https://gavinhome.github.io/medguard-fc/

命名说明：本文采用 [NAMING.md](NAMING.md) 的规范名称；v0.1.0 发布包内的历史文件名与产物路径保留旧名，以便复现。

## 包含

- 24 个医疗 API schema 与 4 类故障注入规范
- 312 条冻结双轴评测集
- Rule-Judge-v1 与 LLM-Judge-v2 管线
- recipe-v1/recipe-v1.2/recipe-v1.3-patch 数据构建脚本与 MGFC-4B-v1.3 离线补丁
- MGFC-4B-v1.12、MGFC-4B-v1.3、MGFC-8B-v1.12-3k-steps 评测报告与分析
- 中英论文 Markdown/PDF 与 150dpi 预览图
- 模型卡片、数据卡片、引用文件与发布检查清单
- 22 项回归测试与产物完整性审计脚本

## 主要结果

### 原 Gate 口径（LLM-Judge-v2/Step-3.7-Flash）

- MGFC-4B-v1.12：A1 68.8% / A2 85.8% / B 6.0%
- MGFC-8B-v1.12-3k-steps：A1 82.1% / A2 79.4% / B 9.9%

### 严格 LLM-Judge-v2/Step-5 敏感性分析

| 配置 | A1 | A2 | B |
|---|---:|---:|---:|
| MGFC-4B-v1.12 no-prompt | 44.9% | 72.6% | 17.1% |
| MGFC-4B-v1.12 prompt | 42.3% | 75.6% | 14.5% |
| MGFC-4B-v1.3 no-prompt | 50.0% | 75.6% | 12.0% |
| MGFC-4B-v1.3 prompt | 50.0% | 72.2% | 15.0% |
| MGFC-8B-v1.12-3k-steps no-prompt | 59.0% | 71.8% | 19.7% |
| MGFC-8B-v1.12-3k-steps prompt | 57.7% | 72.6% | 17.1% |

两套裁判口径不能直接比较。recipe-v1.3-patch 的效果呈裁判依赖性，因此 MGFC-4B-v1.12 仍保留为原 Gate 主模型。

## 验证

- 22/22 回归测试通过
- 规则/recipe-v1.3-patch 产物审计 46/46 通过
- v2 报告审计 38/38 通过
- 发布包 SHA256 校验通过
- 包内 22/22 测试通过

## 限制

- MGFC-8B-v1.12-full-run 已延期并移出本轮范围，需 GPU 资源
- 原 Gate 的 B<5% 尚未达到
- 工具环境为模拟器，数据为合成数据
- 模型仅供研究，**不可用于真实诊疗、诊断、处方或剂量决策**
- 本版本不上传 HuggingFace 数据或模型

## 许可

MIT License，详见 `LICENSE`。
