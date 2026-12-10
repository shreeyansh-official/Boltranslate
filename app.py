import os

import av
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from transformers.models.nllb.tokenization_nllb import FAIRSEQ_LANGUAGE_CODES

from bundle import build_archive
from models import transcribe, translate

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="BolTranslate")


class TranslationRequest(BaseModel):
    text: str = Field(max_length=500)
    source_lang: str = "mar_Deva"
    target_lang: str = "eng_Latn"

    @field_validator("source_lang", "target_lang")
    @classmethod
    def valid_language(cls, value):
        if value not in FAIRSEQ_LANGUAGE_CODES:
            raise ValueError("Unsupported NLLB language code")
        return value


@app.get("/api/languages")
def languages_endpoint():
    return FAIRSEQ_LANGUAGE_CODES



@app.post("/api/translate")
def translate_endpoint(request: TranslationRequest):
    text = request.text.strip()
    if not text:
        raise HTTPException(422, "Enter text or transcribe a Marathi audio clip first.")
    return translate(text, request.source_lang, request.target_lang)


@app.post("/api/transcribe")
def transcribe_endpoint(audio: UploadFile):
    limit = 8 * 1024 * 1024
    path = None
    try:
        content = audio.file.read(limit + 1)
        if not content or len(content) > limit:
            raise HTTPException(413, "Choose an audio file under 8 MB.")
        with NamedTemporaryFile(delete=False) as clip:
            path = clip.name
            clip.write(content)
        try:
            text = transcribe(path)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except av.FFmpegError as error:
            raise HTTPException(422, "The audio could not be decoded.") from error
        if not text:
            raise HTTPException(422, "No speech was detected. Try a clearer recording.")
        return {"text": text}
    finally:
        if path:
            os.unlink(path)
        audio.file.close()


@app.get("/boltranslate-project.zip")
def download():
    return Response(build_archive(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="BolTranslate.zip"'})


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
