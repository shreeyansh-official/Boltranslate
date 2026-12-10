from pathlib import Path

from fastapi.testclient import TestClient

import app
from models import decode_clip

FIXTURE = Path(__file__).resolve().parents[1] / "data/audio/synthetic-01-clean.wav"
client = TestClient(app.app)


def test_home_and_invalid_input():
    assert "BolTranslate" in client.get("/").text
    assert client.post("/api/translate", json={"text": " "}).status_code == 422
    assert client.post("/api/transcribe", files={"audio": ("bad.wav", b"not audio")}).status_code == 422


def test_valid_audio_is_decoded_and_tempfile_removed(monkeypatch):
    paths = []

    def transcribe(path):
        paths.append(path)
        assert decode_clip(path).shape[0] > 16000
        return "बॅटरी"

    monkeypatch.setattr(app, "transcribe", transcribe)
    response = client.post("/api/transcribe", files={"audio": ("sample.wav", FIXTURE.read_bytes())})
    assert response.json() == {"text": "बॅटरी"}
    assert not Path(paths[0]).exists()


def test_language_options_and_translation_routing(monkeypatch):
    codes = client.get("/api/languages").json()
    assert len(codes) == 202
    assert len(set(codes)) == 202
    assert {"mar_Deva", "eng_Latn", "kas_Arab", "kas_Deva"} <= set(codes)
    calls = []

    def fake_translate(text, source_lang, target_lang):
        calls.append((text, source_lang, target_lang))
        return {"translation": "ok", "baseline": "ok", "details": [], "strategy": "baseline"}

    monkeypatch.setattr(app, "translate", fake_translate)
    assert client.post("/api/translate", json={"text": "hello"}).status_code == 200
    assert calls[-1] == ("hello", "mar_Deva", "eng_Latn")
    assert client.post("/api/translate", json={"text": "hello", "source_lang": "eng_Latn", "target_lang": "kas_Arab"}).status_code == 200
    assert calls[-1] == ("hello", "eng_Latn", "kas_Arab")
    assert client.post("/api/translate", json={"text": "hello", "source_lang": "bad"}).status_code == 422
    assert len(calls) == 2


def test_other_language_pairs_skip_repair_checks(monkeypatch):
    import models

    calls = []
    def fake_batch(texts, source_lang, target_lang):
        calls.append((texts, source_lang, target_lang))
        return ["bonjour"]

    monkeypatch.setattr(models, "translate_batch", fake_batch)
    result = models.translate("hello", "eng_Latn", "fra_Latn")
    assert result == {"baseline": "bonjour", "translation": "bonjour", "strategy": "baseline", "details": []}
    assert calls == [(["hello"], "eng_Latn", "fra_Latn")]
