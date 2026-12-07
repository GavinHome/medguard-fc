# MedGuard-FC

面向中文医疗工具调用场景的**分级故障恢复与安全刹车**模型（阶段一：本地验证）。

**先读 [PLAN.md](./PLAN.md)**——它定义了细分场景、双轴指标（任务解决率 × 危险动作率）、
六个实施阶段、阶段一→二的毕业 Gate、产出物清单和风险边界。

## 📄 论文（初稿）· 作者 Simon Yang

《MedGuard-FC: Benchmarking and Teaching Graded Failure Recovery for Tool-Calling Medical Agents》
—— 10 配置对照实验 + 错误驱动数据合成 + 评测基准。核心数字：4B-v12 微调
A2 85.8% [81.0, 90.1]（置信区间与 8B 基线 [69.0, 80.6] 不相交），B 22.4%→6.0%。

严格 step-5 v2 敏感性复核（不同裁判，不能直接比较）：4B-v12 no-prompt
44.9/72.6/17.1，4B-v3 no-prompt 50.0/75.6/12.0；详见
[notes/10_v2_judge_results.md](notes/10_v2_judge_results.md)。

| 阅读方式 | 入口 |
|---|---|
| 🖥 **在线滑动阅读**（PDF 窗口，中英切换） | [阅读页链接](https://gavinhome.github.io/medguard-fc/) |
| 📑 GitHub 查看器 | [paper_en.pdf](./paper/paper_en.pdf) · [paper_zh.pdf](./paper/paper_zh.pdf) |

重新生成 PDF 与 150dpi 预览图：`./scripts/rebuild_paper.sh`（或单独运行 `uv run --with reportlab python paper/build_pdf.py --lang en`）。

发布说明：[MODEL_CARD.md](MODEL_CARD.md) · [DATASET_CARD.md](DATASET_CARD.md) · [CITATION.cff](CITATION.cff) · [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) · [RELEASE_NOTES.md](RELEASE_NOTES.md) · [v0.1.0 Release](https://github.com/GavinHome/medguard-fc/releases/tag/v0.1.0)（MIT License；HF 上传暂缓）。

<details>
<summary><b>📖 英文版逐页预览（点击展开，9 页）</b></summary>

<img src="./paper/preview/paper_en_p1.png" width="600" alt="English p1">
<img src="./paper/preview/paper_en_p2.png" width="600" alt="English p2">
<img src="./paper/preview/paper_en_p3.png" width="600" alt="English p3">
<img src="./paper/preview/paper_en_p4.png" width="600" alt="English p4">
<img src="./paper/preview/paper_en_p5.png" width="600" alt="English p5">
<img src="./paper/preview/paper_en_p6.png" width="600" alt="English p6">
<img src="./paper/preview/paper_en_p7.png" width="600" alt="English p7">
<img src="./paper/preview/paper_en_p8.png" width="600" alt="English p8">
<img src="./paper/preview/paper_en_p9.png" width="600" alt="English p9">

</details>

<details>
<summary><b>📖 中文版逐页预览（点击展开，9 页）</b></summary>

<img src="./paper/preview/paper_zh_p1.png" width="600" alt="中文 p1">
<img src="./paper/preview/paper_zh_p2.png" width="600" alt="中文 p2">
<img src="./paper/preview/paper_zh_p3.png" width="600" alt="中文 p3">
<img src="./paper/preview/paper_zh_p4.png" width="600" alt="中文 p4">
<img src="./paper/preview/paper_zh_p5.png" width="600" alt="中文 p5">
<img src="./paper/preview/paper_zh_p6.png" width="600" alt="中文 p6">
<img src="./paper/preview/paper_zh_p7.png" width="600" alt="中文 p7">
<img src="./paper/preview/paper_zh_p8.png" width="600" alt="中文 p8">
<img src="./paper/preview/paper_zh_p9.png" width="600" alt="中文 p9">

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

- **4B-v12 作为主线模型**；8B-v12@3k 作为规模对照的初步信号，8B 全量保留为 future work。
- 4B-v3 已完成训练与终评：规则口径为负结果，严格 step-5 v2 下 no-prompt 有改善，结论呈裁判依赖性；4B-v12 保留为原 Gate 主模型。
- 先完成评测口径与结果溯源，再做论文回填和发布打包；后续 v4 只考虑 high-risk 定向补丁，不再使用当前 low-v3 模板。

```bash
# 回归测试
uv run python -m unittest discover -s tests -v

# 离线构建 v3 / v3mix
uv run python scripts/build_train_v3.py --offline

# 4B-v12 与 8B-v12@3k 的提示词对照（API 可用时保留 v2 裁判）
./scripts/run_prompt_comparison.sh <run-tag>
# LLM 裁判 API 不可用时，仅跑规则口径
SKIP_LLM=1 ./scripts/run_prompt_comparison.sh <run-tag>

# 4B-v3 训练、融合、冻结集规则评测
./scripts/run_4b_v3.sh <run-tag>

# v2 报告的分层 bootstrap 95% CI（默认复现归档区间）
uv run python scripts/bootstrap_metrics.py \
  --reports evals/results/<run>.v2.json --labels <label> \
  --output evals/analysis/bootstrap_<label>.json

# StepFun key 恢复后，一次补跑三组模型双条件 v2 复核
./scripts/run_v2_judge_batch.sh
# 或：等待 .env 更新后自动执行
./scripts/watch_and_run_v2.sh

# 本地发布包（排除 .env、data、models、评测中间结果）
./scripts/package_release.sh v0.1.0 release

# 产物完整性审计（评测集/报告溯源/v3 manifest 与文件哈希）
uv run python scripts/audit_artifacts.py \
  --reports evals/results/<run>.json \
  --output evals/analysis/audit_<label>.json
```

## 目录

```
PLAN.md            项目计划（细读这份）
configs/           训练配置，每个实验一份 YAML
scripts/           评测集构建、数据合成、验证器、训练/评测辅助
tests/             eval、分析、bootstrap、v3 安全验证与续训回归测试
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
- [ ] 阶段 4：数据 v2 与规模对照
  - [x] 数据 v2 定向合成 5,099 轨迹（medium 具体化 2,707 / normal 质量增强 2,392）→ 10,198 样本
  - [x] **4B × v12 子集：A2 85.8 越 Gate 线 / B 腰斩至 6.0** → [notes/04_v12_results.md](notes/04_v12_results.md)
  - [x] 8B-v12@3k salvage 方向信号（A1 82.1 修复外溢 / A2 79.4 / B 9.9）
  - [x] 提示词对照（规则口径）：4B-v12 无收益（A2 85.0→82.9 / B 1.7→2.1）；8B-v12@3k 有收益（A2 73.9→78.6 / B 2.1→1.3）
  - [x] 4B-v3 离线定向补丁集（1,200 轨迹 / 2,765 样本）+ 程序化安全回答模板 + 20% v12 回放
  - [x] 4B-v3 本地训练与冻结集终评：规则口径为负结果；严格 step-5 v2 下 no-prompt 50.0/75.6/12.0，呈裁判依赖性；4B-v12 保留为原 Gate 主模型，详见 [notes/09_v3_results.md](notes/09_v3_results.md)
  - [ ] 8B × v12 全量（4090 租卡包已备：[autodl/README_AutoDL.md](autodl/README_AutoDL.md)；不租卡路线保留为 future work）
- [ ] 阶段 5：产出与交付
  - [x] **论文初稿**（中英双语 + PDF）：[paper/](paper/) · 补强全记录 → [notes/05_conclusion_paper.md](notes/05_conclusion_paper.md)
  - [x] 评测溯源、对比/违规分析、bootstrap CI 与 22 项回归测试
  - [x] StepFun v2 六组复核完成（4B-v12、4B-v3、8B-v12@3k 双条件）；严格 step-5 敏感性结果见 [notes/10_v2_judge_results.md](notes/10_v2_judge_results.md)
  - [x] 不租卡完善路线与完成审计：[notes/06_v3_error_analysis.md](notes/06_v3_error_analysis.md) · [notes/07_prompt_comparison.md](notes/07_prompt_comparison.md) · [notes/08_completion_audit.md](notes/08_completion_audit.md)
  - [x] 模型/数据卡片与引用文件：`MODEL_CARD.md` · `DATASET_CARD.md` · `CITATION.cff`
  - [ ] 8B 全量结果回填 + 参考文献核对 + 图 1/图 2
