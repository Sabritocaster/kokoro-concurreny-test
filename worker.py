# worker.py  — run multiple instances: python worker.py 8001, 8002, 8003, 8004
import io
import sys
import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import os

os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8001

print(f"[worker:{PORT}] Loading model...")
from kokoro import KPipeline
pipeline = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
print(f"[worker:{PORT}] Ready ✓")

app = FastAPI()

class TTSRequest(BaseModel):
    text: str
    voice: str = "af_heart"

def _synthesize(text: str, voice: str) -> bytes:
    chunks = []
    for gs, ps, audio in pipeline(text, voice=voice):
        if audio is None:
            continue
        if hasattr(audio, 'numpy'):
            audio = audio.numpy()
        chunks.append(audio)
    if not chunks:
        raise RuntimeError("No audio generated")
    out = np.concatenate(chunks)
    buf = io.BytesIO()
    sf.write(buf, out, 24000, format='WAV')
    return buf.getvalue()

@app.post("/tts")
def tts(req: TTSRequest):
    # Synchronous — this worker handles one request at a time, no locking needed
    if not req.text.strip():
        raise HTTPException(400, "empty text")
    try:
        audio = _synthesize(req.text, req.voice)
    except Exception as e:
        raise HTTPException(500, str(e))
    return Response(content=audio, media_type="audio/wav")

@app.get("/health")
def health():
    return {"port": PORT, "status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")