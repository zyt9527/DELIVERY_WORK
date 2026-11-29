# Chen Ning Multimodal Continuity Agent

面向 AI Agent 工程师多模态生成笔试题的可运行交付工程。核心原则是：**先做时间隔离与任务规划，再调用媒体 Provider；生成调用显式 opt-in，默认离线零费用。**

## 1. 快速开始（零费用）

Python 3.10+：

```bash
python -m pip install -r requirements.txt
python -m src.agent.cli --dry-run --all --sales  # 只读材料，不调用模型
python -m src.agent.cli --all --sales             # 本地 mock 媒体，不产生 API 费用
python -m pytest -q
```

换材料时保持 `材料/` 下的 JSON/JSONL 文件结构：

```bash
python -m src.agent.cli --dry-run --all --data-dir /path/to/new/materials
```

## 2. 可选 SiliconFlow Provider

工程已集成硅基流动图像生成与 CosyVoice2 TTS 适配器。**不会自动消耗付费 API 余额**；默认 Provider 是 `mock`，只有明确传 `--provider siliconflow` 才发起云端请求。

在本机设置环境变量（不要把真实 Key 写入仓库、聊天或日志）：

```bash
export SILICONFLOW_API_KEY='你的硅基流动 API Key'
export SILICONFLOW_BASE_URL='https://api.siliconflow.cn/v1'
# 可选：按控制台当前可用模型调整
export SILICONFLOW_IMAGE_MODEL='Kwai-Kolors/Kolors'
export SILICONFLOW_TTS_MODEL='FunAudioLLM/CosyVoice2-0.5B'
export SILICONFLOW_TTS_VOICE='FunAudioLLM/CosyVoice2-0.5B:anna'
```

先核对账户余额、模型可用性与单次价格，再运行单项小样：

```bash
python -m src.agent.cli --voice-anchor --provider siliconflow
python -m src.agent.cli --trigger T2 --provider siliconflow
python -m src.agent.cli --trigger T1 --provider siliconflow
```

确认结果和费用后，再分别执行 T3、T4、T5、T6，最后执行：

```bash
python -m src.agent.cli --all --sales --provider siliconflow
```

SiliconFlow 图像模型通过 `images/generations` 生成；T1/T3/T6 将项目内纯文字生成的合成定妆照作为 image-to-image 参考输入（具体能力取决于所选模型是否支持图像变体）。T6 要求模型留白纸，随后程序叠加精确字样；仍需人工检查纸张位置、透视和可读性。T2/T5 使用 CosyVoice2 的系统预置女声 `anna`，并在合成指令中描述四川口音、赶路情绪或唱 K 后沙哑状态；`--voice-anchor --provider siliconflow` 可生成同一预置音色的短参考音；未使用任何真人录音或动态音色克隆。

## 3. 安全与费用

- `.env.example` 仅是配置模板；真实 API Key 只放在本机环境变量。
- 默认 `--provider mock`，绝不因环境里恰好存在 Key 就调用付费服务。
- 云端日志记录模型、Provider、耗时、seed、Trace ID、语音音色与脚本；费用字段为 `null`，因为本地无法可靠推算平台实时价格，需以硅基流动控制台账单为准。
- 题目要求素材不得公开；不要把该仓库设为公开仓库。
- 输出图片带有 AI 生成来源标识/水印策略应遵循平台规则；本项目不通过去水印规避来源标识。

## 4. 架构

- `src/agent/core.py`：材料解析、UTC 截断、时区换算、任务规划和硬规则校验。
- `src/providers/mock_provider.py`：零费用离线演示 Provider。
- `src/providers/siliconflow_provider.py`：可选云端图像/TTS Provider。
- `src/agent/sales.py`：Casa Lume 销售附加题事实约束。
- `src/agent/cli.py`：编排、输出落盘、JSONL 调用日志。
- `tests/`：时间泄漏、时区、承诺、材料替换、销售事实和 Provider 配置测试。
- `scripts_verify_media.py`：校验 `outputs/` 下图片与 WAV 的完整性，并同步 `evaluation.json` 的技术检查段。

## 5. 交付状态与重要质量边界

已完成多模态 Agent 工程落地，T1-T6 六个任务均可自动规划并执行；其中 **T1 图片、T2 语音、T5 语音达到可交付质量**，已冻结在 `outputs/approved/`。**T3、T4、T6 已完成生成链路与失败审计，但媒体质量未达到交付级标准**，当前版本保留失败样本与否决原因于 `outputs/rejected/`，体现了系统的自动审核、重试与风险控制能力。这不是"六个任务全部高质量完成"。

- **已完成并通过**：T1 图片、T2 语音、T5 语音、全流程规划、自动化测试、日志审计、附加题规则引擎。
- **已完成工程实现但媒体未达标**：T3 图片、T4 图片、T6 图片。
- **原因**：文生图模型对复杂细粒度角色约束遵循不足；图像编辑在部分任务上仍未满足交付级视觉验收标准。

具体否决原因见 `outputs/rejected/rejection_report.json`。云端 Provider 已实际调用并完成人工核验：T1 通过 Qwen 图像编辑达到可交付质量；T3/T4/T6 未通过验收。离线输出是流程验证素材，不等同于生产级照片或自然语音。即使使用同一张合成参考图与相同 seed，图像模型也不能保证严格的人脸身份一致；儿童 T3 是基于虚构成人角色描述的儿童化艺术呈现，不具备生物识别级身份验证。输出图片带有 AI 生成来源标识/水印策略应遵循平台规则；本项目不通过去水印规避来源标识。

## 6. 文件说明

- `outputs/plans/`：T1-T6 规划 JSON 与评测结果。
- `outputs/approved/`：通过人工验收的 T1 图片与 T2/T5 语音，冻结为最终交付资产。
- `outputs/images/`、`outputs/audio/`：离线与云端生成媒体，包括未达标版本。
- `outputs/rejected/`：T3/T4/T6 未达标样本、早期失败样例与 `rejection_report.json` 否决原因。
- `logs/generation.jsonl`：离线运行与生成调用记录。
- `docs/technical_report.md`：设计、评测、限制与升级路线。
