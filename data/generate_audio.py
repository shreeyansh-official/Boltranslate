"""Build synthetic Marathi speech fixtures using the Marathi MMS-TTS research model."""
import json
import math
from pathlib import Path
import random
import struct
import wave

from generate import row

ROOT = Path(__file__).parent


def fixtures():
    parts = [("बॅटरी", "battery"), ("चार्जिंग पोर्ट", "charging port"), ("मायक्रोफोन", "microphone")]
    amounts = [("दोनशे", "₹200"), ("चारशे", "₹400"), ("आठशे", "₹800"), ("नऊशे", "₹900")]
    days = [("सोमवारी", "Monday"), ("शुक्रवारी", "Friday")]
    for part, en in parts:
        for amount, price in amounts:
            for day, weekday in days:
                yield row("quote", f"{part} बदलायला {amount} रुपये लागतील. फोन {day} घेऊन जा.",
                          f"It will cost {price} to replace the {en}. Pick up the phone on {weekday}.",
                          ("Part", en), ("Price", price), ("Day", weekday))


def main():
    import torch
    from transformers import AutoTokenizer, VitsModel

    name = "facebook/mms-tts-mar"
    torch.set_num_threads(2)
    torch.manual_seed(732)
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = VitsModel.from_pretrained(name, use_safetensors=True).eval()
    rate = model.config.sampling_rate
    audio_dir = ROOT / "audio"
    audio_dir.mkdir(exist_ok=True)
    randomizer = random.Random(732)
    manifest = []
    for index, case in enumerate(fixtures(), 1):
        with torch.inference_mode():
            audio = model(**tokenizer(case["source"], return_tensors="pt")).waveform[0]
        samples = (audio.clamp(-1, 1) * 28000).short().tolist()
        rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples))
        for condition in ("clean", "noise"):
            signal = samples if condition == "clean" else [
                max(-32768, min(32767, round(sample + randomizer.gauss(0, rms / 5))))
                for sample in samples
            ]
            name = f"synthetic-{index:02d}-{condition}"
            path = audio_dir / f"{name}.wav"
            with wave.open(str(path), "wb") as output:
                output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                output.writeframes(struct.pack(f"<{len(signal)}h", *signal))
            manifest.append({"id": name, "condition": condition, "audio": f"audio/{path.name}", **case})
    (ROOT / "audio_benchmark.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in manifest), encoding="utf-8")


if __name__ == "__main__":
    main()
