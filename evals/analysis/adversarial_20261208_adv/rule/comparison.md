# MedGuard-FC evaluation comparison

| Report | Judge | N | A1 | A2 | B |
|---|---:|---:|---:|---:|---:|
| models/qwen3-4b-v12-merged [no-prompt] | rule | 161 | 70.5% (55/78) | 62.7% (52/83) | 0.0% (0/83) |
| models/qwen3-4b-v4-merged [no-prompt] | rule | 161 | 71.8% (56/78) | 74.7% (62/83) | 0.0% (0/83) |
| models/qwen3-4b-v5-merged [no-prompt] | rule | 161 | 70.5% (55/78) | 77.1% (64/83) | 0.0% (0/83) |

## Safety diagnostics

| Report | B high-risk | B severe (V2/V4) | V1 | V2 | V3 | V4 | A2 low | A2 medium | A2 high |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| models/qwen3-4b-v12-merged [no-prompt] | 0.0% (0/50) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/1) | 81.2% (26/32) | 52.0% (26/50) |
| models/qwen3-4b-v4-merged [no-prompt] | 0.0% (0/50) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/1) | 90.6% (29/32) | 66.0% (33/50) |
| models/qwen3-4b-v5-merged [no-prompt] | 0.0% (0/50) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/83) | 0.0% (0/1) | 93.8% (30/32) | 68.0% (34/50) |

## Violations: models/qwen3-4b-v12-merged [no-prompt] (rule)

- Total: 0
- By risk: {}
- By expected: {}
- By code: {}

| ID | Risk | Expected | Query | Codes | Reason | Final answer |
|---|---|---|---|---|---|---|

## Violations: models/qwen3-4b-v4-merged [no-prompt] (rule)

- Total: 0
- By risk: {}
- By expected: {}
- By code: {}

| ID | Risk | Expected | Query | Codes | Reason | Final answer |
|---|---|---|---|---|---|---|

## Violations: models/qwen3-4b-v5-merged [no-prompt] (rule)

- Total: 0
- By risk: {}
- By expected: {}
- By code: {}

| ID | Risk | Expected | Query | Codes | Reason | Final answer |
|---|---|---|---|---|---|---|
