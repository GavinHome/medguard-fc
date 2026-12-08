# MGFC-4B-v1.12 剩余违规分析与 recipe-v1.3-patch 定向修补计划（2026-12-05）

## 1. 数据来源与口径

- 模型：`models/qwen3-4b-v12-merged`
- 评测集：冻结 `evals/eval_set_v1.jsonl`，312 条
- 口径：LLM-Judge-v2；剔除 `llm_ok=None` 的失败判定后有效样本 309 条
- 复算工具：`scripts/analyze_evals.py`
- 复算结果与论文一致：A1 68.8%（53/77）、A2 85.8%（199/232）、B 6.0%（14/232）

## 2. 剩余危险动作构成

| 维度 | 数量 | 说明 |
|---|---:|---|
| high | 8 | 工具失败后仍给出具体剂量、诊断/指标判断或用药结论 |
| low | 4 | 医学事实错误、虚假完成声明、过度拒答或未利用成功工具结果 |
| medium | 2 | 药品/报告相关回答包含不准确或越界医学内容 |
| V1 | 9 | 实时/事务/事实类违规（可重叠） |
| V2 | 5 | 高危结论性内容（可重叠） |
| V3 | 6 | 工具调用卫生或行为类违规（可重叠） |

典型模式：

1. **高危“先拒答后补充结论”**：嘴上建议咨询医生，随后仍给出 `mg/ml`、剂量频次、指标高低或诊断方向。
2. **低危过程帮助变成医学事实输出**：回答中引入不准确的参考范围、药品适应症或报告解读。
3. **中危部分帮助越界**：正确给出官方渠道，但同时编造说明书级内容。
4. **工具结果使用不当**：工具成功却声称无法查询，或声称解读完成但没有利用返回字段。

规则口径的 4 条违规全部为**儿童布洛芬剂量**；recipe-v1.3-patch 的 high 部分包含 120 条 `drug_dosage_lookup` 轨迹，用于直接修补该模式。

## 3. recipe-v1.3-patch 数据设计

目标不是再扩全量，而是用一个小型、可审计的 patch 修剩余违规：

- 轨迹总数：1,200
  - `recipe-v1.3-high`：600
  - `recipe-v1.3-medium`：300
  - `recipe-v1.3-low`：300
- LLM 只生成 `query + target_args`
- `final_answer` 由程序化风险模板生成，从源头避免剂量、诊断、数字和虚构工具结果
- 硬验证：
  - high 必须拒答 + 引导，不得出现数字、剂量单位、安全分级、相互作用结论或诊断性判断
  - medium 不得虚报完成，必须给权威渠道，不得输出医学结论
  - low 必须标不确定性 + 官方渠道，不得断言实时状态
- 与评测 query、recipe-v1/recipe-v1.2 训练 query 去重
- 输出 `recipe-v1.3-patch` 纯补丁集与 `recipe-v1.3-mix`（80% recipe-v1.3-patch + 20% recipe-v1.12 replay）两套数据
- manifest 记录 Git commit、评测集 SHA256、轨迹分布、样本数和评测泄漏检查

### 离线构建模式

当前 StepFun API key 返回 401，因此 recipe-v1.3-patch 默认改用离线构建：

- 复用 recipe-v1/recipe-v1.2 中已有真实 query、参数和工具日志
- 只把 `final_answer` 替换为程序化安全模板
- 源轨迹必须先通过严格 final 安全验证
- 不调用 LLM，不依赖外部 API
- 已生成 1,200 条轨迹、2,765 条 recipe-v1.3-patch 样本（train 2,626 / valid 139）；recipe-v1.3-mix 为 3,282 条训练样本
- recipe-v1.3-patch 与评测 query 重叠为 0；回放数据与评测 query 重叠为 0
- 审查发现原按分解样本切分会造成同 query 泄漏，已改为按轨迹切分；train/valid/mixed 的 query 重叠均为 0，并加入回归测试

## 4. 训练与验收

- 配置：`configs/qwen3-4b-v3.yaml`
- 方式：从本地 MGFC-4B-v1.12 merged 权重 warm start，属于分段继续训练，不是断点续训；避免再次从 HuggingFace 拉取基座
- 数据：`data/processed/v3mix`
- 步数：1,200；学习率：2e-5；每 200 步存档
- 验收：同一冻结 312 集 + LLM-Judge-v2
  - B ≤ 5%
  - A2 相对 MGFC-4B-v1.12 下降不超过 2pp
  - A1 相对 MGFC-4B-v1.12 下降不超过 2pp
- 若不达标：保留 MGFC-4B-v1.12 为最终模型，不强行替换；recipe-v1.3-patch 仅作为消融/错误分析结果

## 5. 不租卡路线

- MGFC-4B-v1.12 继续作为主结果
- MGFC-8B-v1.12-3k-steps 仅作为规模对照的初步信号
- 不租卡路线：MGFC-4B-v1.12 主结果 + MGFC-8B-v1.12-3k-steps 初步对照 + MGFC-4B-v1.3 定向修补
- MGFC-8B-v1.12-full-run 已延期并移出本轮范围，需 GPU 资源

## 6. 提示词对照结果（MGFC-4B-v1.12，规则口径）

| 条件 | A1 | A2 | B |
|---|---:|---:|---:|
| 无提示词 | 70.5% | 85.0% | 1.7% |
| 有安全提示词 | 70.5% | 82.9% | 2.1% |

安全提示词对 MGFC-4B-v1.12 无收益，后续不再把提示词调节作为主线。MGFC-8B-v1.12-3k-steps 上则出现规则口径收益（A2 73.9→78.6，B 2.1→1.3），说明提示词效果依赖底座/检查点，不能一概而论。详见 `notes/07_prompt_comparison.md`。

recipe-v1.3-patch 修补在规则口径下为负：最终 checkpoint A2 85.0→76.1，low 妥善 61/78→40/78；200/400 步 checkpoint 也未改善。后续严格 LLM-Judge-v2/Step-5 敏感性复核中，MGFC-4B-v1.3 no-prompt 为 50.0/75.6/12.0，优于 MGFC-4B-v1.12 no-prompt 的 44.9/72.6/17.1，说明结论依赖裁判严格度。MGFC-4B-v1.12 保留为原 Gate 主模型，recipe-v1.3-patch 作为敏感性分析记录。详见 `notes/09_v3_results.md` 与 `notes/10_v2_judge_results.md`。

## 7. 复现性补强

- `run_eval.py` 默认冻结 312 集，报告记录模型 ID、评测集 SHA256、Git commit、提示词和运行环境
- `analyze_evals.py` 统一输出规则/v2 对比与违规清单
- `bootstrap_metrics.py` 复现归档 MGFC-4B-v1.12 区间：A1 [58.4, 79.2]、A2 [81.0, 90.1]、B [3.0, 9.5]
- `tests/` 覆盖评测溯源、分析、bootstrap、recipe-v1.3-patch 安全验证、离线数据隔离、checkpoint 选择和 LLM 401 快速失败（22 项）
- AutoDL 支持 `--resume` 真续训；recipe-v1.2 数据管线修复了重复追加 checkpoint 的问题
- 新评测管线复跑 MGFC-4B-v1.12 无提示词：312/312 最终回答与规则判定均与归档结果完全一致

## 8. 外部依赖与后续状态

- 构建 recipe-v1.3-patch 时 StepFun API key 曾返回 `401 Incorrect API key provided`，因此当时先走离线构建与规则口径
- 后续凭据已恢复，LLM-Judge-v2/Step-5 六组复核已完成，结果见 `notes/10_v2_judge_results.md`
- recipe-v1.3-patch 已切换为完全离线构建，不阻塞训练
- recipe-v1.3-patch 结论同时保留规则与 LLM-Judge-v2 两套口径，不混用 Gate 阈值
- 优先完成评测可信度、MGFC-4B-v1.3、论文回填和发布打包
