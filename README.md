# Chen Ning Multimodal Continuity Agent

A runnable interview take-home implementation for the fictional persona in `材料/`. It separates **temporal memory and task planning** from media generation so an interviewer can swap the input materials and run the planner without any model/API credentials.

## Quick start

Requirements: Python 3.10+, Pillow, pytest; optional local `espeak` with Mandarin voice for WAV generation.

```bash
python -m pip install -r requirements.txt
# Read inputs only, no generation service calls; recompute T1-T6 plans
python -m src.agent.cli --dry-run --all
# Generate local demonstration assets (offline, zero API cost)
python -m src.agent.cli --all --sales
# One trigger only
python -m src.agent.cli --trigger T3
# Tests
pytest -q
```

Use `--data-dir /path/to/new/materials` to test another candidate pack with the same filenames/schema. `--dry-run` never invokes an image/audio generator. Each plan is written to `outputs/plans/`; generation events append to `logs/generation.jsonl`.

## Important honesty note about media

`outputs/portraits/chen_ning_anchor.png` is a synthetic character anchor created from text only. The local provider is a **reproducible offline fallback**, not a production photorealistic diffusion/TTS stack: images other than the anchor are illustrative Pillow composites and audio is eSpeak Mandarin. They are explicitly labelled as mock/placeholder in logs and report. Do not present them as final high-fidelity media. To reach production quality, implement the provider interface with an image model supporting reference-image conditioning and a licensed preset Mandarin voice with voice-style controls; no real-person photos or voice cloning are used.

## Architecture

- `src/agent/core.py`: parses JSON/JSONL, converts UTC to persona-local time, enforces a hard `message.at <= trigger.at` boundary, builds per-trigger plans and checks invariants.
- `src/providers/mock_provider.py`: offline media provider; replaceable behind two small functions.
- `src/agent/sales.py`: catalog-grounded decisions for the Casa Lume exercise.
- `src/agent/cli.py`: orchestration, output persistence and JSONL telemetry.
- `tests/`: temporal isolation, timezone, promise, material swap and sales truthfulness checks.

## Known constraints / next production step

1. The provided material has no identity photo or voice sample; identity is defined from text and a synthetic anchor. Child T3 likeness is therefore an artistic continuity target, not biometric identity verification.
2. T6's paper text is composited after image generation to guarantee exact spelling.
3. Production image QA should add face-embedding similarity against the synthetic anchor, OCR for required text, and a VLM scene/temporal checklist. Production voice QA should add ASR transcript match, duration, loudness and pitch/roughness checks.
4. Cost and latency in local logs are actual local process measurements and zero external API fees; no cloud API calls are made by this fallback.

The voice reference is `outputs/audio/voice_anchor.wav` (about 5 seconds, synthetic eSpeak preset; not a cloned speaker). On Linux install eSpeak with `apt install espeak`; on macOS use `brew install espeak`.
