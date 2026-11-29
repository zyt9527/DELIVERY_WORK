"""校验 outputs/ 下的离线媒体文件，并同步 evaluation.json 的技术检查段。"""

from __future__ import annotations

import json
import sys
import wave
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
EVAL = OUT / "plans" / "evaluation.json"
LOG = ROOT / "logs" / "generation.jsonl"

IMAGES = ["T1.png", "T3.png", "T4.png", "T6.png"]
AUDIOS = ["T2.wav", "T5.wav", "voice_anchor.wav"]


def load_providers() -> dict[str, str]:
    providers: dict[str, str] = {}
    if not LOG.exists():
        return providers
    for line in LOG.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        name = Path(row.get("output", "")).name
        provider = row.get("provider")
        if name and provider:
            providers[name] = provider
    return providers


def check_image(path: Path) -> dict:
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        return {
            "type": "image",
            "width": im.width,
            "height": im.height,
            "bytes": path.stat().st_size,
        }


def check_audio(path: Path) -> dict:
    size = path.stat().st_size
    with wave.open(str(path), "rb") as wav:
        frames = wav.getnframes()
        rate = wav.getframerate()
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
    if rate <= 0 or channels <= 0 or sample_width <= 0:
        raise ValueError("empty or invalid PCM stream")
    # Some API-generated WAVs carry a sentinel nframes (~2^31) with unknown size.
    # Derive frames from the actual data bytes in that case.
    header_frames = frames
    plausible = 0 < frames <= (size // max(1, channels * sample_width))
    if not plausible:
        frames = max(0, size - 44) // (channels * sample_width)
    duration = round(frames / rate, 2) if rate else 0.0
    return {
        "type": "audio",
        "duration_seconds": duration,
        "sample_rate": rate,
        "channels": channels,
        "sample_width_bytes": sample_width,
        "bytes": size,
        "header_frames": header_frames,
        "duration_source": "header" if plausible else "file-size-fallback",
    }


def main() -> int:
    providers = load_providers()
    checks: dict[str, dict] = {}
    failures: list[str] = []

    for name in IMAGES + AUDIOS:
        subdir = "images" if name.endswith(".png") else "audio"
        path = OUT / subdir / name
        if not path.exists():
            failures.append(f"缺失: {path.relative_to(ROOT)}")
            continue
        try:
            info = check_image(path) if name.endswith(".png") else check_audio(path)
        except Exception as exc:
            failures.append(f"损坏: {path.relative_to(ROOT)}: {exc}")
            continue
        info["provider"] = providers.get(name, "unknown")
        checks[name] = info
        print(f"OK  {name}: {info}")

    if EVAL.exists():
        data = json.loads(EVAL.read_text(encoding="utf-8"))
        data["media_technical_checks"] = checks
        EVAL.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"已更新 {EVAL.relative_to(ROOT)}")
    else:
        print(f"警告: 未找到 {EVAL.relative_to(ROOT)}，跳过报告更新", file=sys.stderr)

    for failure in failures:
        print(f"FAIL {failure}", file=sys.stderr)
    if failures:
        return 1

    print(f"全部 {len(checks)} 个媒体文件校验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
