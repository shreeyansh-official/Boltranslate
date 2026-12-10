"""Run paired translation benchmarks with speech inference in its own process."""
import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from details import values
from models import transcribe, translate_many

ROOT = Path(__file__).resolve().parent


def score(expected, observed, totals):
    totals["matched"] += sum((expected & observed).values())
    totals["expected"] += sum(expected.values())
    totals["extra"] += sum((observed - expected).values())
    totals["exact_cases"] += expected == observed


def report(totals, count):
    return {**totals, "cases": count, "detail_recall": totals["matched"] / totals["expected"] if totals["expected"] else None}


def evaluate(rows, transcripts=None):
    baseline, protected, strategies = Counter(), Counter(), Counter()
    transcript_details = Counter()
    for offset in range(0, len(rows), 8):
        chunk = rows[offset:offset + 8]
        texts = [row["source"] if transcripts is None else transcripts[row["id"]] for row in chunk]
        batch = iter(translate_many([text for text in texts if text]))
        for text, row in zip(texts, chunk, strict=True):
            expected = Counter((item["kind"], item["value"]) for item in row["details"])
            if transcripts is not None:
                score(expected, values(text), transcript_details)
            result = next(batch) if text else {"baseline": "", "translation": "", "strategy": "empty"}
            strategies[result["strategy"]] += 1
            score(expected, values(result["baseline"]), baseline)
            score(expected, values(result["translation"]), protected)
        print(f"Scored {offset + len(chunk)}/{len(rows)} cases", flush=True)
    observed = {"baseline": report(baseline, len(rows)), "detail_preserving": report(protected, len(rows)),
                "strategy_counts": dict(strategies)}
    if transcripts is not None:
        observed["transcript"] = report(transcript_details, len(rows))
    return observed


def read_rows(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def transcribe_manifest(path, output):
    rows = read_rows(path)
    with output.open("w", encoding="utf-8") as file:
        for index, row in enumerate(rows, 1):
            text = transcribe(path.parent / row["audio"])
            file.write(json.dumps({"id": row["id"], "text": text}, ensure_ascii=False) + "\n")
            file.flush()
            print(f"Transcribed {index}/{len(rows)} clips", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", type=Path, default=ROOT / "data/text_benchmark.jsonl")
    parser.add_argument("--audio", type=Path, help="JSONL manifest with paths relative to the manifest")
    parser.add_argument("--output", type=Path, default=ROOT / "results.json")
    parser.add_argument("--transcribe-only", action="store_true", help="Write one transcript per line")
    parser.add_argument("--cached-transcripts", type=Path, help="Use output from --transcribe-only")
    parser.add_argument("--skip-text", action="store_true", help="Only evaluate the audio benchmark")
    args = parser.parse_args()
    if (args.transcribe_only or args.cached_transcripts or args.skip_text) and not args.audio:
        parser.error("These options require --audio.")
    os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")

    if args.transcribe_only:
        transcribe_manifest(args.audio, args.output)
        return

    result = {}
    if not args.skip_text:
        result["text"] = evaluate(read_rows(args.text))
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.audio:
        with TemporaryDirectory() as temp:
            transcript_path = args.cached_transcripts
            if transcript_path is None:
                transcript_path = Path(temp) / "transcripts.jsonl"
                subprocess.run([sys.executable, __file__, "--transcribe-only", "--audio", str(args.audio),
                                "--output", str(transcript_path)], check=True)
            transcripts = {row["id"]: row["text"] for row in read_rows(transcript_path)}
        result["audio"] = evaluate(read_rows(args.audio), transcripts)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
