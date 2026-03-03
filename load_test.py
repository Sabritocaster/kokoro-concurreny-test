# load_test.py
import asyncio
import httpx
import time
import statistics

BASE_URL = "http://localhost:8000"

TEST_TEXTS = [
    "The quick brown fox jumps over the lazy dog.",
    "Hello, this is a test of the Kokoro text to speech system.",
    "Machine learning models have revolutionized natural language processing.",
    "Please process this audio request as fast as possible.",
    "San Francisco is a beautiful city by the bay.",
]

async def single_request(client: httpx.AsyncClient, request_id: int) -> dict:
    text = TEST_TEXTS[request_id % len(TEST_TEXTS)]
    start = time.perf_counter()
    status = "ok"
    audio_size = 0

    try:
        r = await client.post(
            f"{BASE_URL}/tts",
            json={"text": text, "voice": "af_heart"},
            timeout=120.0
        )
        if r.status_code != 200:
            status = f"error {r.status_code}: {r.text[:200]}"  # print actual error
        else:
            audio_size = len(r.content)
    except Exception as e:
        status = f"exception: {e}"

    elapsed = time.perf_counter() - start
    icon = "✓" if audio_size > 0 else "✗"
    print(f"  [{icon}] req {request_id:>3} — {elapsed:.2f}s  {audio_size/1024:.0f}KB  {status}")
    return {"id": request_id, "elapsed": elapsed, "status": status, "ok": audio_size > 0}

async def run_test(concurrency: int):
    print(f"\n{'='*50}")
    print(f"  Concurrency: {concurrency} simultaneous requests")
    print(f"{'='*50}")

    wall_start = time.perf_counter()

    async with httpx.AsyncClient() as client:
        tasks = [single_request(client, i) for i in range(concurrency)]
        results = await asyncio.gather(*tasks)

    wall_time = time.perf_counter() - wall_start
    times = [r["elapsed"] for r in results if r["status"] == "ok"]
    errors = [r for r in results if r["status"] != "ok"]

    if times:
        print(f"\n  Results ({len(times)}/{concurrency} succeeded):")
        print(f"  Median:  {statistics.median(times):.2f}s")
        print(f"  P95:     {sorted(times)[int(len(times)*0.95)]:.2f}s")
        print(f"  Max:     {max(times):.2f}s")
        print(f"  Min:     {min(times):.2f}s")
        print(f"  Under 2s: {sum(1 for t in times if t < 2.0)}/{len(times)}")
        print(f"  Wall time: {wall_time:.2f}s")
    if errors:
        print(f"\n  ❌ {len(errors)} errors")

async def main():
    # Warm up — first request is always slow (model already loaded by initializer,
    # but first inference has JIT overhead)
    print("Warming up (1 request)...")
    async with httpx.AsyncClient() as client:
        await single_request(client, 0)

    # Ramp up concurrency to find your M1's breaking point
    for concurrency in [1, 10, 50, 100]:
        await run_test(concurrency)
        await asyncio.sleep(2)  # let workers cool down between runs

if __name__ == "__main__":
    asyncio.run(main())