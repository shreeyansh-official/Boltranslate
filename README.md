# BolTranslate

A translator for all 202 NLLB language and script options, with Marathi-to-English repair support. Enter text, upload a recording, or record directly in the browser. Review the editable Marathi transcript and translate it. Repair detail checks apply to Marathi-to-English translations. Audio transcription is Marathi-only.

## Run on Windows

Install 64-bit Python 3.12. Open PowerShell in the extracted BolTranslate folder and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 3000
```

Open `http://localhost:3000` in Chrome or Edge. The first text and audio requests download pretrained weights from Hugging Face. Allow several gigabytes of free disk space for packages and models. A CPU is sufficient. The verified runtime used Linux and Python 3.12. These Windows commands use the same Python version and CPU packages.

On Linux, use `python3.12 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. On macOS, install `torch==2.7.1` from PyPI and use `.venv/bin/python`. Browser microphone access requires localhost or HTTPS and permission from the user.

## Try the two workflows

1. Click **Try an example**, then **Translate**. Review the matches under **Detail check**.
2. Upload `data/audio/synthetic-01-clean.wav` or say "????? ??????? ????? ????? ??????." Review the transcript, edit it if needed, and translate. Audio clips can be up to 60 seconds and 8 MB. Text input can contain up to 500 characters.

## Reproduce the evaluation

```shell
python evaluate.py --audio data/audio_benchmark.jsonl --output results.json
```

Use your virtual environment's Python for this and the following commands. To reuse the included transcripts rather than rerun speech recognition, add `--cached-transcripts data/benchmark_transcripts.jsonl`. The 160 text cases come from three sentence templates. The 48 audio fixtures contain 24 Marathi MMS-TTS utterances in clean and artificially noisy conditions. All cases are synthetic and cover a limited vocabulary. See `PROJECT_REPORT.md` for the methodology and limitations.

- `python data/generate.py` rebuilds the text dataset.
- `python data/generate_audio.py` rebuilds the audio fixtures. It downloads the Marathi MMS-TTS model on first use. Regeneration was verified on Linux.
- `python -m pip install pytest httpx` and `python -m pytest -q` run the deterministic tests. They use a real WAV fixture and stub model inference where appropriate.
- `python bundle.py BolTranslate.zip` creates a source archive.

## Project layout

| File | Purpose |
| --- | --- |
| `app.py`, `web/` | FastAPI endpoints and responsive browser app |
| `models.py` | Whisper speech recognition, NLLB translation and guarded retry |
| `details.py` | Recognizes and compares supported repair details |
| `data/` | Reference sentences, field annotations and synthetic WAV clips |
| `evaluate.py`, `results.json` | Reproducible benchmark and measured results |
| `PROJECT_REPORT.md` | Architecture, experiment and demonstration notes |

## Models and data

- Translation uses [NLLB-200 Distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M), a research model under CC BY-NC 4.0. Use it for noncommercial academic evaluation under its model terms.
- Speech recognition uses [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) and the [Whisper Small conversion](https://huggingface.co/Systran/faster-whisper-small).
- Speech fixtures were synthesized with [Marathi MMS-TTS](https://huggingface.co/facebook/mms-tts-mar) under CC BY-NC 4.0. The archive contains original generated fixtures, benchmark scripts and application code. Model weights and third-party packages are installed separately.

Model inference runs on the app server. On a localhost install that means your own computer. Hosted previews send recordings to their hosting machine. The app removes its temporary audio file after each request.

