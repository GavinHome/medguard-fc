#!/bin/zsh
# Deprecated: the original loop retried from zero because mlx-lm's CLI resume
# loads adapter weights only; it does not restore optimizer state or global step.
# Use autodl/train_4090.py --resume for true checkpoint resume, or keep
# MGFC-8B-v1.12-full-run as future work and continue with the local MGFC-4B-v1.3 line.
echo "本地 8B 自动续跑已停用：原循环并未真续训，每次都会从零开始。" >&2
echo "请使用 AutoDL --resume，或按 README 的不租卡路线继续 MGFC-4B-v1.3。" >&2
exit 1
