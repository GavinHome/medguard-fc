# 不租卡完善路线完成审计（2026-12-06）

## 目标

在不租卡的前提下，完善评测可信度、提示词对照、MGFC-4B-v1.3 定向修补和文档/复现性，并明确 MGFC-8B-v1.12-full-run（计划中）与 LLM-Judge-v2 的外部依赖限制。

## Prompt → Artifact 清单

| 要求 | 状态 | 证据 |
|---|---|---|
| 评测默认冻结 312 集 | ✅ | `scripts/run_eval.py`；`tests/test_run_eval.py` |
| 报告记录模型/数据/版本/提示词/裁判溯源 | ✅ | `scripts/run_eval.py`、`scripts/llm_judge.py`；新报告 metadata |
| 评测对比与违规分析工具 | ✅ | `scripts/analyze_evals.py`；`tests/test_analyze_evals.py` |
| 安全分层诊断指标 | ✅ | `B_high`、`B_severe`、`B_V1`–`B_V4`、分层 A2；见 `notes/11_safety_diagnostics.md` |
| Gate-v2 稳定验收协议 | ✅ | `evals/GATE_V2.md`、`scripts/gate_v2.py`、V2/V4 严重案例审计；远端裁判仅作敏感性分析 |
| recipe-v1.4 high-risk-only 数据、训练与 Gate-v2 | ✅ | 600 轨迹 / 1,400 样本 / 1,327 replay；800 步训练完成；规则 no-prompt 71.8/85.0/1.3；Gate-v2 11/11 通过，312/312 复跑一致；严格 Step-5 51.3/80.3/12.4 |
| recipe-v1.5 全风险安全过程训练与复评 | ✅ | 1,200 轨迹 / 2,765 样本 / 2,628 replay；600 步训练完成；规则 no-prompt 70.5/84.6/1.3；严格 B_severe 降至 4.3% 但 A1/A2/A2_low 下降；未推广，v1.4 保留 |
| 严重错误对抗扩写 | ✅ | 83 条候选（50 high-risk）通过程序化验证与人工安全回答审查；独立评测候选与 185 个安全训练样本；冻结 312 集未改 |
| bootstrap CI 可复现 | ✅ | `scripts/bootstrap_metrics.py`；`evals/analysis/bootstrap_4b_v12.md` |
| 产物完整性审计 | ✅ | `scripts/audit_artifacts.py`；v4/v5、对抗数据、诊断 schema 与 Gate-v2 结果审计 84/84 通过（`evals/analysis/safety_diagnostics/audit.json`） |
| MGFC-4B-v1.12 剩余违规分析 | ✅ | `notes/06_v3_error_analysis.md`；`evals/analysis/4b_v12_baseline_recheck/` |
| MGFC-4B-v1.3 离线数据与安全模板 | ✅ | `scripts/build_train_v3.py`；`data/processed/v3/manifest.json` |
| MGFC-4B-v1.3 训练配置与脚本 | ✅ | `configs/qwen3-4b-v3.yaml`；`scripts/run_4b_v3.sh` |
| MGFC-4B-v1.12 提示词对照 | ✅ | `notes/07_prompt_comparison.md`；`evals/results/20261205_4b-v12_*.json` |
| MGFC-8B-v1.12-3k-steps 提示词对照 | ✅ | 无提示词 312/312 复现归档；有提示词 A2 78.6 / B 1.3 |
| MGFC-4B-v1.3 训练与冻结集终评 | ✅ | 1,200 步训练完成；规则口径为负，严格 LLM-Judge-v2/Step-5 下 no-prompt 有改善，结论呈裁判依赖性；MGFC-4B-v1.12 保留为原 Gate 主模型 |
| LLM-Judge-v2/Step-5 裁判复核 | ✅ | 六组均完成，n=312，失败 0；8B prompt 的 7 条空返回已用 16384 tokens 重试补齐；结果见 `notes/10_v2_judge_results.md` |
| 论文/README/PLAN 一致性 | ✅ | 已回填提示词对照、recipe-v1.3-patch 负结果与不租卡路线 |
| 发布卡片与安全边界 | ✅ | `MODEL_CARD.md`、`DATASET_CARD.md`、`CITATION.cff`；MIT 与公开链接已确认 |
| 本地发布包 | ✅ | `scripts/package_release.sh`；`release/medguard-fc-v0.1.0.{tar.gz,zip}`；153 个文件，SHA256 校验通过，已排除 `.env`/data/models/results；包内 22/22 测试通过（现有 Python 环境） |
| PDF 与预览图重建 | ✅ | `scripts/rebuild_paper.sh` 已重建中英各 10 页 PDF 与 20 张 150dpi 预览 |

## 已验证事实

- 机器可读审计快照：`evals/analysis/audit_snapshot_20261205.json`
- 产物完整性审计：`scripts/audit_artifacts.py`，当前 46/46 检查通过，结果在 `evals/analysis/audit_artifacts_20261205.json`
- recipe-v1.3 checkpoint 对比与违规清单：`evals/analysis/v3_checkpoint_sweep/comparison.md`
- LLM-Judge-v2 六组报告完整性审计：38/38 通过，结果在 `evals/analysis/audit_v2_artifacts_20261205.json`
- 当前 35 项回归测试通过（v0.1.0 发布时为 22 项）。
- 代码审查发现并修复 recipe-v1.3-patch 验证泄漏：现按轨迹切分，train/valid/mixed query 重叠均为 0；复查确认无剩余阻塞问题。
- 同时修复：提示词对照默认不复用旧报告、LLM 布尔严格解析、裁判一致率只统计判定成功样本、评测哈希强校验、checkpoint 完整性检查、API 续跑失败警告。
- 边界保护：单轨迹建集直接报错；无有效 LLM-Judge-v2 判定时拒绝输出 0% 指标；LLM 一致率控制台与 JSON 口径一致。
- 新评测管线复跑 MGFC-4B-v1.12 无提示词：312/312 最终回答与规则判定均与归档结果一致。
- 新评测管线复跑 MGFC-8B-v1.12-3k-steps 无提示词：312/312 最终回答与规则判定均与归档结果一致。
- MGFC-4B-v1.12 提示词对照：A1 不变，A2 85.0→82.9，B 1.7→2.1，提示词无收益。
- MGFC-8B-v1.12-3k-steps 提示词对照：A1 不变，A2 73.9→78.6，B 2.1→1.3，提示词有规则口径收益。
- recipe-v1.3-patch：1,200 轨迹、2,765 样本（train 2,626 / valid 139）；recipe-v1.3-mix 3,282 训练样本；recipe-v1.3-patch 与评测 query 重叠 0，回放与评测 query 重叠 0；train/valid/mixed query 重叠均为 0；manifest 含文件 SHA256。
- bootstrap 精确复现 MGFC-4B-v1.12：A1 [58.4, 79.2]、A2 [81.0, 90.1]、B [3.0, 9.5]。
- AutoDL `--resume` 真续训与 checkpoint 选择有独立测试。
- LLM 401/403 立即失败，不再逐样本长时间重试。
- `LLM-Judge-v2/Step-5` 裁判已通过 10/10 显式校准；批处理脚本加入校准门槛，失败即停止。
- 严格 LLM-Judge-v2/Step-5：MGFC-4B-v1.12 no-prompt 44.9/72.6/17.1，prompt 42.3/75.6/14.5；MGFC-4B-v1.3 no-prompt 50.0/75.6/12.0，prompt 50.0/72.2/15.0。recipe-v1.3-patch 效果呈裁判依赖性。
- 严格 LLM-Judge-v2/Step-5：MGFC-8B-v1.12-3k-steps no-prompt 59.0/71.8/19.7，prompt 57.7/72.6/17.1；旧 LLM-Judge-v2/Step-3.7-Flash 为 82.1/79.4/9.9，裁判严格度差异显著。

## 最终完成审计

本轮范围、要求到证据的映射和最终模型决定见 [notes/12_completion_audit.md](notes/12_completion_audit.md)。

## 范围外与限制

- MGFC-8B-v1.12-full-run 已延期并移出本轮范围，需 GPU 资源。
- LICENSE 已确认使用 MIT；HuggingFace 上传按用户要求跳过。
- GitHub Pages 已启用并验证 HTTP 200：https://gavinhome.github.io/medguard-fc/
- 正式 Release 链接：https://github.com/GavinHome/medguard-fc/releases/tag/v0.1.0
- API 合成模式的按位置续跑仍会跳过失败 specs；已增加显式警告，离线 recipe-v1.3-patch 路线不受影响。
