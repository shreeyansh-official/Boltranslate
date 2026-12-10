"""Load model weights on demand and share them across requests."""
import os
from functools import cache
from threading import Lock

from details import compare, prepare, restore, values

TRANSLATION_MODEL = "facebook/nllb-200-distilled-600M"
_lock = Lock()


@cache
def translation_model():
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    torch.set_num_threads(int(os.getenv("MODEL_THREADS", "2")))
    tokenizer = AutoTokenizer.from_pretrained(TRANSLATION_MODEL, src_lang="mar_Deva")
    model = AutoModelForSeq2SeqLM.from_pretrained(TRANSLATION_MODEL).eval()
    return tokenizer, model


def translate_batch(texts, source_lang="mar_Deva", target_lang="eng_Latn"):
    import torch

    with _lock, torch.inference_mode():
        tokenizer, model = translation_model()
        tokenizer.src_lang = source_lang
        tokens = tokenizer(texts, padding=True, return_tensors="pt")
        result = model.generate(**tokens, forced_bos_token_id=tokenizer.convert_tokens_to_ids(target_lang),
                                max_new_tokens=min(192, 2 * tokens.input_ids.shape[1] + 24), num_beams=3)
        return tokenizer.batch_decode(result, skip_special_tokens=True)


def translate_many(texts, source_lang="mar_Deva", target_lang="eng_Latn"):
    if not texts:
        return []
    if (source_lang, target_lang) != ("mar_Deva", "eng_Latn"):
        baselines = translate_batch(texts, source_lang, target_lang)
        return [{"baseline": result, "translation": result, "strategy": "baseline", "details": []}
                for result in baselines]
    baselines = translate_batch(texts)
    pending = {}
    for index, (text, baseline) in enumerate(zip(texts, baselines, strict=True)):
        if values(text) != values(baseline):
            protected, expected = prepare(text)
            if expected:
                pending[index] = (protected, expected)

    retries = translate_batch([protected for protected, _ in pending.values()]) if pending else []
    corrected = {}
    for (index, (_, expected)), retry in zip(pending.items(), retries, strict=True):
        candidate = restore(retry, expected)
        if candidate and values(candidate) == values(texts[index]):
            corrected[index] = candidate

    results = []
    for index, (text, baseline) in enumerate(zip(texts, baselines, strict=True)):
        output = corrected.get(index, baseline)
        details = compare(text, output)
        strategy = "baseline"
        if index in corrected:
            strategy = "protected"
        elif any(not detail["ok"] for detail in details):
            strategy = "review"
        results.append({"baseline": baseline, "translation": output, "strategy": strategy, "details": details})
    return results


def translate(text, source_lang="mar_Deva", target_lang="eng_Latn"):
    return translate_many([text], source_lang, target_lang)[0]


@cache
def speech_model():
    from faster_whisper import WhisperModel

    return WhisperModel("small", device="cpu", compute_type="int8",
                        cpu_threads=int(os.getenv("MODEL_THREADS", "2")))


def decode_clip(path):
    """Decode to mono PCM and stop as soon as the clip exceeds one minute."""
    import av
    import numpy as np

    rate = 16000
    resampler = av.AudioResampler(format="s16", layout="mono", rate=rate)
    chunks = []
    length = 0

    def append(frames):
        nonlocal length
        for frame in frames:
            length += frame.samples
            if length > 60 * rate:
                raise ValueError("Choose an audio clip between 0.25 and 60 seconds.")
            chunks.append(frame.to_ndarray().ravel())

    with av.open(str(path)) as container:
        if not container.streams.audio:
            raise ValueError("The file does not contain an audio track.")
        for frame in container.decode(audio=0):
            append(resampler.resample(frame))
        append(resampler.resample(None))
    if length < rate / 4:
        raise ValueError("Choose an audio clip between 0.25 and 60 seconds.")
    return np.concatenate(chunks).astype(np.float32) / 32768


def transcribe(path):
    audio = decode_clip(path)
    with _lock:
        segments, _ = speech_model().transcribe(audio, language="mr", task="transcribe", beam_size=1,
                                                vad_filter=True, condition_on_previous_text=False, temperature=0.0,
                                                without_timestamps=True, max_new_tokens=min(224, max(64, len(audio) // 500)))
        return " ".join(segment.text.replace("\ufffd", "").strip() for segment in segments).strip()
