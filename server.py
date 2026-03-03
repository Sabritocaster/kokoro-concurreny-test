# server.py — full corrected file
import asyncio
import httpx
import itertools
import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from contextlib import asynccontextmanager

WORKER_PORTS = [8001, 8002, 8003, 8004]
WORKER_URLS  = [f"http://127.0.0.1:{p}/tts" for p in WORKER_PORTS]

_counter    = itertools.cycle(range(len(WORKER_URLS)))
_semaphores = [asyncio.Semaphore(1) for _ in WORKER_URLS]
_client: httpx.AsyncClient = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _client
    _client = httpx.AsyncClient(timeout=30.0)

    # Warm up
    for p in WORKER_PORTS:
        try:
            r = await _client.get(f"http://127.0.0.1:{p}/health")
            print(f"[gateway] worker:{p} → {r.json()}")
        except Exception as e:
            print(f"[gateway] WARNING worker:{p} unreachable — {e}")

    yield

    await _client.aclose()

app = FastAPI(lifespan=lifespan)

class TTSRequest(BaseModel):
    text: str
    voice: str = "af_heart"

async def call_worker(idx: int, text: str, voice: str) -> bytes:
    async with _semaphores[idx]:
        r = await _client.post(WORKER_URLS[idx], json={"text": text, "voice": voice}, timeout=30.0)
        r.raise_for_status()
        return r.content

async def call_any_free_worker(text: str, voice: str) -> bytes:
    start_idx = next(_counter)
    for i in range(len(WORKER_URLS)):
        idx = (start_idx + i) % len(WORKER_URLS)
        if _semaphores[idx]._value > 0:
            return await call_worker(idx, text, voice)
    return await call_worker(start_idx, text, voice)

@app.post("/tts")
async def tts(req: TTSRequest):
    if not req.text.strip():
        raise HTTPException(400, "empty text")
    start = time.perf_counter()
    try:
        audio = await call_any_free_worker(req.text, req.voice)
    except httpx.HTTPStatusError as e:
        raise HTTPException(500, f"worker error: {e.response.text}")
    except Exception as e:
        raise HTTPException(502, str(e))
    elapsed = time.perf_counter() - start
    print(f"[gateway] {len(req.text)} chars → {elapsed:.2f}s")
    return Response(content=audio, media_type="audio/wav",
                    headers={"X-Latency": f"{elapsed:.3f}"})

@app.get("/health")
async def health():
    free = sum(1 for s in _semaphores if s._value > 0)
    return {"workers": len(WORKER_URLS), "free": free, "busy": len(WORKER_URLS) - free}