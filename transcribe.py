"""英語動画をWhisperで文字起こしし、日本語に翻訳する。

使い方:
    python transcribe.py input/video.mp4
    python transcribe.py input/video.mp4 --model medium --no-translate
    python transcribe.py input/video.mp4 --formats srt txt json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import whisper
from deep_translator import GoogleTranslator
from tqdm import tqdm


@dataclass
class Segment:
    index: int
    start: float
    end: float
    text_en: str
    text_ja: str = ""


def format_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def transcribe(video_path: Path, model_name: str) -> list[Segment]:
    print(f"[1/3] Whisperモデル '{model_name}' を読み込み中...", flush=True)
    model = whisper.load_model(model_name)

    print(f"[2/3] 文字起こし中: {video_path.name}", flush=True)
    result = model.transcribe(str(video_path), language="en", verbose=False)

    return [
        Segment(
            index=i + 1,
            start=float(seg["start"]),
            end=float(seg["end"]),
            text_en=seg["text"].strip(),
        )
        for i, seg in enumerate(result["segments"])
    ]


def translate(segments: list[Segment]) -> None:
    print(f"[3/3] 日本語へ翻訳中 ({len(segments)}セグメント)...", flush=True)
    translator = GoogleTranslator(source="en", target="ja")
    for seg in tqdm(segments, unit="seg"):
        if not seg.text_en:
            continue
        try:
            seg.text_ja = translator.translate(seg.text_en) or ""
        except Exception as e:
            print(f"  警告: セグメント{seg.index}の翻訳失敗: {e}", file=sys.stderr)
            seg.text_ja = ""


def write_srt(segments: Iterable[Segment], path: Path, *, japanese: bool) -> None:
    lines: list[str] = []
    for seg in segments:
        text = seg.text_ja if japanese else seg.text_en
        if not text:
            continue
        lines.append(str(seg.index))
        lines.append(f"{format_timestamp(seg.start)} --> {format_timestamp(seg.end)}")
        lines.append(text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_txt(segments: Iterable[Segment], path: Path, *, japanese: bool) -> None:
    lines = [(seg.text_ja if japanese else seg.text_en) for seg in segments]
    path.write_text("\n".join(l for l in lines if l), encoding="utf-8")


def write_json(segments: Iterable[Segment], path: Path) -> None:
    payload = [
        {
            "index": s.index,
            "start": s.start,
            "end": s.end,
            "text_en": s.text_en,
            "text_ja": s.text_ja,
        }
        for s in segments
    ]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="英語動画を文字起こし→日本語訳")
    p.add_argument("video", type=Path, help="入力動画/音声ファイル")
    p.add_argument(
        "--model",
        default="small",
        choices=["tiny", "base", "small", "medium", "large", "large-v3", "turbo"],
        help="Whisperモデル (デフォルト: small)",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="出力ディレクトリ (デフォルト: output/)",
    )
    p.add_argument(
        "--formats",
        nargs="+",
        default=["srt", "txt"],
        choices=["srt", "txt", "json"],
        help="出力フォーマット (デフォルト: srt txt)",
    )
    p.add_argument("--no-translate", action="store_true", help="翻訳をスキップ")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    if not args.video.exists():
        print(f"エラー: 入力ファイルが見つかりません: {args.video}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = args.video.stem

    segments = transcribe(args.video, args.model)
    if not segments:
        print("警告: セグメントが取得できませんでした", file=sys.stderr)
        return 1

    if not args.no_translate:
        translate(segments)

    for fmt in args.formats:
        if fmt == "srt":
            write_srt(segments, args.output_dir / f"{stem}.en.srt", japanese=False)
            if not args.no_translate:
                write_srt(segments, args.output_dir / f"{stem}.ja.srt", japanese=True)
        elif fmt == "txt":
            write_txt(segments, args.output_dir / f"{stem}.en.txt", japanese=False)
            if not args.no_translate:
                write_txt(segments, args.output_dir / f"{stem}.ja.txt", japanese=True)
        elif fmt == "json":
            write_json(segments, args.output_dir / f"{stem}.json")

    print(f"\n完了: {args.output_dir.resolve()} に出力しました")
    return 0


if __name__ == "__main__":
    sys.exit(main())
