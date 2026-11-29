# 交付状态（最终版）

- [x] 读取题目材料与结构化 JSON/JSONL，实现 T1–T6 只读规划（`--dry-run --all --sales`）。
- [x] UTC 时间硬截断、时区换算、承诺状态与事实约束校验；`tests/` 共 14 项自动化测试全部通过。
- [x] 离线零费用 Provider（Pillow 图像 + macOS `say`/eSpeak 语音）与 JSONL 全量调用日志。
- [x] SiliconFlow 可选云端 Provider：Kolors 文生图、Qwen-Image-Edit-2509 图像编辑、CosyVoice2 TTS；默认 mock，付费调用显式 opt-in。
- [x] 云端调用已在本机显式 opt-in 下实际执行，日志含模型、参数、seed、耗时、Trace ID；费用字段为 `null`，以控制台账单为准。
- [x] 人工视觉/听觉验收：T1 图片、T2 语音、T5 语音通过，冻结于 `outputs/approved/`；5 秒定声参考音一并冻结。
- [x] T3/T4/T6 已生成但媒体未达标，样本与否决原因归档于 `outputs/rejected/`（含 `rejection_report.json`），不冒充通过。
- [x] 附加题 S1–S4 事实约束规则引擎：`src/agent/sales.py` 与 `outputs/plans/sales-decisions.json`。
- [x] 说明文档：`README.md`、`docs/technical_report.md`。
- [x] `.git` 目录存在，满足"含 `.git` 的压缩包"提交形式。

## 验收边界

未达标项：T3/T4/T6。原因：文生图/图像编辑对复杂细粒度角色约束（狗啃刘海左右不对称、餐桌食物同框、纸上手写精确文字、儿童真实感）遵循不足。保留失败样本与否决原因是交付的一部分，体现自动审核与风险控制能力，而非将未达标图片冒充通过。云端费用以硅基流动控制台账单为准；日志 `cost_usd: null` 表示不伪造金额。
