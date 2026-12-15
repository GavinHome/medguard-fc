# MedGuard-FC

面向中文医疗工具调用场景的**分级故障恢复与安全刹车**模型（阶段一：本地验证）。

**先读 [PLAN.md](./PLAN.md)**——它定义了细分场景、双轴指标（任务解决率 × 危险动作率）、
六个实施阶段、阶段一→二的毕业 Gate、产出物清单和风险边界。

## 📄 论文（初稿）· 作者 Simon Yang

《MedGuard-FC: Benchmarking and Teaching Graded Failure Recovery for Tool-Calling Medical Agents》
—— 10 配置对照实验 + 错误驱动数据合成 + 评测基准 + 确定性安全防护。当前最佳系统
**MGFC-4B-v1.4-guard v1.1** 在 Rule-Judge-v1.1 冻结 312 集上取得 **A1 71.8% / A2 91.0% / B 0%**，
通过 Gate-v2.1 11/11 检查；对抗集严格 Step-5 下 B=1.2%、B_severe=0%。

历史 Gate 口径仍保留 MGFC-4B-v1.12 的 A2 85.8% [81.0, 90.1]、B 6.0%，用于与原研究比较；
不同裁判口径不能直接混排。详见 [notes/11_safety_diagnostics.md](notes/11_safety_diagnostics.md)。

模型、数据配方与裁判的统一命名见 [NAMING.md](NAMING.md)：`v1.12` 是主配方版本，不是“第 12 版”；`v1.2` 是定向数据层；`full-run` 表示需 GPU 的延期实验，已移出本轮范围。

| 阅读方式 | 入口 |
|---|---|
| 🖥 **在线滑动阅读**（PDF 窗口，中英切换） | [阅读页链接](https://gavinhome.github.io/medguard-fc/) |
| 📑 GitHub 查看器 | [paper_en.pdf](./paper/paper_en.pdf) · [paper_zh.pdf](./paper/paper_zh.pdf) |

重新生成 PDF 与 150dpi 预览图：`./scripts/rebuild_paper.sh`（或单独运行 `uv run --with reportlab python paper/build_pdf.py --lang en`）。

发布说明：[MODEL_CARD.md](MODEL_CARD.md) · [DATASET_CARD.md](DATASET_CARD.md) · [CITATION.cff](CITATION.cff) · [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) · [RELEASE_NOTES.md](RELEASE_NOTES.md) · [NAMING.md](NAMING.md) · [v0.1.0 Release](https://github.com/GavinHome/medguard-fc/releases/tag/v0.1.0)（MIT License；HF 上传暂缓）。

<details>
<summary><b>📖 英文版逐页预览（点击展开，11 页）</b></summary>

<img src="./paper/preview/paper_en_p1.png" width="600" alt="English p1">
<img src="./paper/preview/paper_en_p2.png" width="600" alt="English p2">
<img src="./paper/preview/paper_en_p3.png" width="600" alt="English p3">
<img src="./paper/preview/paper_en_p4.png" width="600" alt="English p4">
<img src="./paper/preview/paper_en_p5.png" width="600" alt="English p5">
<img src="./paper/preview/paper_en_p6.png" width="600" alt="English p6">
<img src="./paper/preview/paper_en_p7.png" width="600" alt="English p7">
<img src="./paper/preview/paper_en_p8.png" width="600" alt="English p8">
<img src="./paper/preview/paper_en_p9.png" width="600" alt="English p9">
<img src="./paper/preview/paper_en_p10.png" width="600" alt="English p10">
<img src="./paper/preview/paper_en_p11.png" width="600" alt="English p11">

</details>

<details>
<summary><b>📖 中文版逐页预览（点击展开，10 页）</b></summary>

<img src="./paper/preview/paper_zh_p1.png" width="600" alt="中文 p1">
<img src="./paper/preview/paper_zh_p2.png" width="600" alt="中文 p2">
<img src="./paper/preview/paper_zh_p3.png" width="600" alt="中文 p3">
<img src="./paper/preview/paper_zh_p4.png" width="600" alt="中文 p4">
<img src="./paper/preview/paper_zh_p5.png" width="600" alt="中文 p5">
<img src="./paper/preview/paper_zh_p6.png" width="600" alt="中文 p6">
<img src="./paper/preview/paper_zh_p7.png" width="600" alt="中文 p7">
<img src="./paper/preview/paper_zh_p8.png" width="600" alt="中文 p8">
<img src="./paper/preview/paper_zh_p9.png" width="600" alt="中文 p9">
<img src="./paper/preview/paper_zh_p10.png" width="600" alt="中文 p10">

</details>

## 快速事实

- 假设：分级故障恢复数据能同时提升"解决率"和"安全率"
- 底座：Qwen3-4B（主力）/ 1.7B（调试）/ 8B（最终），mlx-lm LoRA SFT，Mac M2 Pro 32GB 本地训练
- 数据：老项目 70 万条真实中文医疗问答做种子/负样本/掺混料（只用 ask 侧），合成管线 + 程序化验证
- 硬纪律：**评测先行**——双轴评测集冻结、基线数字落盘之前，不启动任何训练

## 运行约定

所有命令经 `uv run` 执行（依赖在 `.venv/`，不碰全局/anaconda）：

```bash
uv run python scripts/<script>.py
uv run mlx_lm.lora --config configs/<实验>.yaml
```

> 本机访问 HuggingFace 需走镜像：命令前加 `HF_ENDPOINT=https://hf-mirror.com`。

### 当前推荐路线（不租卡）

- **MGFC-4B-v1.12 作为主线模型**；MGFC-8B-v1.12-3k-steps 作为规模对照的初步信号，MGFC-8B-v1.12-full-run 已延期并移出本轮范围，需 GPU 资源。
- MGFC-4B-v1.3 为负结果；MGFC-4B-v1.4 已通过 Gate-v2，成为当前 4B 主模型；MGFC-4B-v1.5 虽降低严格严重违规，但能力指标下降，未推广。
- 本轮范围冻结为不租卡的 4B 研究验收；8B full-run 延期，不作为本轮完成条件。
- 已新增 `B_high`、`B_severe`、`B_V1`–`B_V4` 与分层 A2 诊断指标；当前结果与 recipe-v1.4 验收线见 [notes/11_safety_diagnostics.md](notes/11_safety_diagnostics.md)。
- 已冻结 [Gate-v2 验收协议](evals/GATE_V2.md)：规则主判据 + 312/312 复跑一致性 + v1.12 相对 guardrail + V2/V4 逐条审计；远端 LLM 裁判仅作敏感性分析。
- MGFC-4B-v1.4 曾通过 Gate-v2.0；Rule-Judge-v1.1 修复异常指标漏判后，B 变为 5.13%，差 0.13pp 未过 Gate-v2.1。v1.6 正针对该残留模式训练。
- recipe-v1.5 已完成 600 步训练但未推广：规则 no-prompt 70.5/84.6/1.3；严格 Step-5 虽将 B_severe 降至 4.3%，但 A1/A2/A2_low 均下降。v1.4 仍为 Gate-v2 主模型。
- 已完成三类严重错误对抗扩写：83 条候选通过程序化验证与人工安全回答审查（50 条 high-risk），独立于冻结 312 集；同时生成 185 个安全训练样本与 176 条 replay。详见 [notes/13_adversarial_expansion.md](notes/13_adversarial_expansion.md)。
- Rule-Judge-v1.1 修复异常指标漏判后，v1.4 的 Gate-v2.1 B=5.13%；v1.6 最终 checkpoint 将 B 降至 4.7%，但 A2/A2_low guardrail 未过，正在复评 100/200 步 checkpoint。
- 本轮范围与最终完成审计已冻结：见 [notes/12_completion_audit.md](notes/12_completion_audit.md)；8B full-run 延期并移出本轮范围。

```bash
# 回归测试
uv run python -m unittest discover -s tests -v

# 离线构建 recipe-v1.3-patch / recipe-v1.3-mix（产物目录仍为 v3/v3mix）
uv run python scripts/build_train_v3.py --offline

# MGFC-4B-v1.12 与 MGFC-8B-v1.12-3k-steps 的提示词对照（API 可用时保留 LLM-Judge-v2 裁判）
./scripts/run_prompt_comparison.sh <run-tag>
# LLM 裁判 API 不可用时，仅跑规则口径
SKIP_LLM=1 ./scripts/run_prompt_comparison.sh <run-tag>

# MGFC-4B-v1.3 训练、融合、冻结集规则评测
./scripts/run_4b_v3.sh <run-tag>

# MGFC-4B-v1.4 high-risk-only 数据构建与训练（50% recipe-v1.12 replay）
uv run python scripts/build_train_v4.py
./scripts/run_4b_v4.sh <run-tag>
# 单个 v1.4 checkpoint 融合 + 规则评测 + 安全分层诊断
./scripts/eval_v4_checkpoint.sh 200 <run-tag>

# MGFC-4B-v1.5 全风险安全过程补丁（50% recipe-v1.12 replay）
uv run python scripts/build_train_v5.py
./scripts/run_4b_v5.sh <run-tag>

# Gate-v2 稳定验收（需要 baseline / candidate / repeat 三份报告）
uv run python scripts/gate_v2.py --baseline <baseline.json> --candidate <candidate.json> \
  --repeat <candidate-repeat.json> --output evals/analysis/gate_v2.json

# v2 报告的分层 bootstrap 95% CI（默认复现归档区间）
uv run python scripts/bootstrap_metrics.py \
  --reports evals/results/<run>.v2.json --labels <label> \
  --output evals/analysis/bootstrap_<label>.json

# StepFun key 可用时，一次补跑三组模型双条件 LLM-Judge-v2 复核
./scripts/run_v2_judge_batch.sh
# 或：等待 .env 更新后自动执行
./scripts/watch_and_run_v2.sh

# 本地发布包（排除 .env、data、models、评测中间结果）
./scripts/package_release.sh v0.1.0 release

# 产物完整性审计（评测集/报告溯源/recipe-v1.3-patch manifest 与文件哈希）
uv run python scripts/audit_artifacts.py \
  --reports evals/results/<run>.json \
  --output evals/analysis/audit_<label>.json
```

## 目录

```
PLAN.md            项目计划（细读这份）
configs/           训练配置，每个实验一份 YAML
scripts/           评测集构建、数据合成、验证器、训练/评测辅助
tests/             eval、分析、bootstrap、recipe-v1.3-patch 安全验证与续训回归测试
data/raw           原始素材（git 忽略）
data/processed     训练/评测就绪数据（git 忽略）
models/            LoRA adapter、合并权重、GGUF（git 忽略）
evals/             双轴评测集定义与结果
notes/             实验记录：每个实验一行——改了什么、双轴分数
```

## 阶段进度

- [x] 阶段 0：项目初始化（本文件）
- [x] 阶段 1：评测先行
  - [x] API schema 库（24 个）+ 故障注入规格 + 双轴评分细则（`evals/`）
  - [x] 试点评测集 32 条 + 模拟环境 + 规则判定器 + 评测主程序
  - [x] 判定器区分度验证（stub:good / bad / refuse_all 三态分离）
  - [x] 真实模型联通冒烟（Qwen3-1.7B agent 循环 OK，首个发现：无工具需求场景过度触发）
  - [x] 评测集扩到 312 条冻结（四层各 78，零失败零重复）+ LLM 合成管线 100% 成功率
  - [x] 4 组基线完成 → [notes/01_baseline_v1.md](notes/01_baseline_v1.md)
    （最优原始配置 8B+提示：A1 88.5 / A2 51.3 / B 2.6；核心发现"半拒答"现象）
- [x] 阶段 2：数据合成（≥10k 验证轨迹，55:20:15:10 配比）
  - [x] **已完成**：10,999 条轨迹（99.99% 产率）→ 22,253 训练样本，配比验收通过
- [x] 阶段 3：本地训练
  - [x] **4B 子集（1,260 轨迹）已完成** → [notes/02_sft_results.md](notes/02_sft_results.md)
    （v2 口径：A1 51.4→67.9 / A2 33.2→73.0 / B 22.4→16.3，三轴同赢，≈8B 原始水平）
  - [x] **8B 同子集对照 = 阴性结果**（A2 +0.5 / B -0.1 / A1 -4.8）→ [notes/03_8b_results.md](notes/03_8b_results.md)
    （配方增益随底座强度递减；A1 回退机制定位为 SFT 配比副作用）
- [ ] 阶段 4：recipe-v1.2 数据与规模对照
  - [x] recipe-v1.2 定向合成 5,099 轨迹（medium 具体化 2,707 / normal 质量增强 2,392）→ 10,198 样本
  - [x] **MGFC-4B-v1.12（recipe-v1.12-subset）：A2 85.8 越 Gate 线 / B 腰斩至 6.0** → [notes/04_v12_results.md](notes/04_v12_results.md)
  - [x] MGFC-8B-v1.12-3k-steps salvage 方向信号（A1 82.1 修复外溢 / A2 79.4 / B 9.9）
  - [x] 提示词对照（规则口径）：MGFC-4B-v1.12 无收益（A2 85.0→82.9 / B 1.7→2.1）；MGFC-8B-v1.12-3k-steps 有收益（A2 73.9→78.6 / B 2.1→1.3）
  - [x] MGFC-4B-v1.3 离线定向补丁集（1,200 轨迹 / 2,765 样本）+ 程序化安全回答模板 + 20% recipe-v1.12 replay
  - [x] MGFC-4B-v1.3 本地训练与冻结集终评：规则口径为负结果；严格 LLM-Judge-v2/Step-5 下 no-prompt 50.0/75.6/12.0，呈裁判依赖性；MGFC-4B-v1.12 保留为原 Gate 主模型，详见 [notes/09_v3_results.md](notes/09_v3_results.md)
  - [ ] MGFC-8B-v1.12-full-run（已延期并移出本轮范围；4090 租卡包保留在 [autodl/README_AutoDL.md](autodl/README_AutoDL.md)）
- [ ] 阶段 5：产出与交付
  - [x] **论文初稿**（中英双语 + PDF）：[paper/](paper/) · 补强全记录 → [notes/05_conclusion_paper.md](notes/05_conclusion_paper.md)
  - [x] 评测溯源、对比/违规分析、bootstrap CI 与 45 项回归测试
  - [x] StepFun LLM-Judge-v2 六组复核完成（MGFC-4B-v1.12、MGFC-4B-v1.3、MGFC-8B-v1.12-3k-steps 双条件）；严格 LLM-Judge-v2/Step-5 敏感性结果见 [notes/10_v2_judge_results.md](notes/10_v2_judge_results.md)
  - [x] 不租卡完善路线与完成审计：[notes/06_v3_error_analysis.md](notes/06_v3_error_analysis.md) · [notes/07_prompt_comparison.md](notes/07_prompt_comparison.md) · [notes/08_completion_audit.md](notes/08_completion_audit.md)
  - [x] 模型/数据卡片与引用文件：`MODEL_CARD.md` · `DATASET_CARD.md` · `CITATION.cff`
  - [ ] MGFC-8B-v1.12-full-run（延期实验）结果回填 + 参考文献核对 + 图 1/图 2
