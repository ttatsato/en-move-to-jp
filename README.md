# en-movie-to-jp

英語の動画ファイルを [OpenAI Whisper](https://github.com/openai/whisper) で文字起こしし、日本語に翻訳して書き起こすツール。

## 出力

- `<name>.en.srt` / `<name>.ja.srt` — タイムスタンプ付き字幕
- `<name>.en.txt` / `<name>.ja.txt` — プレーンテキスト
- `<name>.json` — セグメント単位の構造化データ（任意）

## セットアップ

### 1. 前提

- macOS / Linux
- `ffmpeg` (Whisperが動画→音声変換に使用)
- Python **3.10〜3.12 推奨**（Whisper/PyTorchは 3.14 に未対応の可能性があるため、`pyenv` でバージョンを切り替えてください）

```bash
brew install ffmpeg
pyenv install 3.12.7
pyenv local 3.12.7
```

### 2. 仮想環境と依存インストール

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

> **Apple Silicon の GPU (MPS) を使いたい場合**: PyTorch は自動的に MPS を検出します。`torch.backends.mps.is_available()` で確認可能。

## 使い方

```bash
# 標準（smallモデル、SRT + TXT を英日両方出力）
python transcribe.py input/sample.mp4

# 精度重視（mediumモデル）
python transcribe.py input/sample.mp4 --model medium

# 高速確認（tinyモデル、翻訳スキップ）
python transcribe.py input/sample.mp4 --model tiny --no-translate

# JSONも出力
python transcribe.py input/sample.mp4 --formats srt txt json
```

## モデル選択の目安

| モデル | サイズ | 速度 | 精度 | 用途 |
|--------|-------|------|------|------|
| `tiny` | 39MB | 速 | 低 | 動作確認 |
| `base` | 74MB | 速 | 中低 | 短い動画 |
| `small` | 244MB | 中 | 中 | **デフォルト推奨** |
| `medium` | 769MB | 遅 | 高 | 一般的な用途 |
| `large-v3` | 1.5GB | 最遅 | 最高 | 重要な動画 |
| `turbo` | 809MB | 速 | 高 | large相当の精度で高速 |

## 翻訳について

- 既定では `deep-translator` 経由で Google 翻訳を利用（無料・APIキー不要）
- 大量・機密性のある動画では、DeepL API などへの差し替えを推奨
- `translate()` 関数 (`transcribe.py`) を書き換えるだけで他の翻訳バックエンドに切り替え可能

## ディレクトリ構成

```
.
├── transcribe.py        # メインスクリプト
├── requirements.txt
├── input/               # 入力動画を置く
└── output/              # 結果がここに出力される
```
