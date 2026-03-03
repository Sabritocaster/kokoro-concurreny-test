# Kokoro Load Test Setup

Bu klasordeki test akisi iki parcadan olusur:

- `start.sh`: 4 adet worker (`8001-8004`) ve 1 adet gateway (`8000`) baslatir.
- `load_test.py`: `http://localhost:8000/tts` uzerine eszamanli istek gonderir.

## Yeni bir bilgisayarda gerekenler

Bu kurulum, mevcut repo icindeki calisan ortam baz alinarak hazirlandi:

- Python `3.11.x`
- Internet erisimi (ilk calistirmada `hexgrad/Kokoro-82M` modeli indiriliyor)
- Portlar `8000`, `8001`, `8002`, `8003`, `8004` bosta olmali

Not:

- Kod `PYTORCH_ENABLE_MPS_FALLBACK=1` kullaniyor. Bu, ozellikle Apple Silicon macOS uzerinde faydali.
- Linux veya Windows'ta da ayni Python bagimliliklariyla calisabilir, ancak MPS hizlandirmasi kullanilmaz.

## Kurulum

Repo kok dizininde:

```bash
python3.11 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r kokoro/requirements.txt
```

Eger `python3.11` yoksa, sisteminizdeki `python3` ile ayni surumu kullanin.

## Servisi baslatma

Ilk terminalde, repo kok dizininde:

```bash
bash kokoro/start.sh
```

Bu script:

- 4 adet `worker.py` prosesi aciyor
- Her worker'in `/health` endpoint'ini bekliyor
- Sonra `server.py` gateway'ini `:8000` uzerinde baslatiyor

Hazirlik kontrolu icin:

```bash
curl http://localhost:8000/health
```

## Load test calistirma

Ikinci terminalde, repo kok dizininde:

```bash
source venv/bin/activate
python kokoro/load_test.py
```

Script sirayla su eszamanlilik seviyelerini dener:

- `1`
- `10`
- `50`
- `100`

Ilk istek isinma amaclidir; model yuklendikten sonra gercek olcumler baslar.

## Sorun cikarsa kontrol edilecekler

- `ModuleNotFoundError` aliyorsaniz: `venv` aktif olmayabilir veya `pip install -r kokoro/requirements.txt` eksik kalmis olabilir.
- `Connection refused` aliyorsaniz: `bash kokoro/start.sh` halen calismiyor olabilir.
- Ilk acilis cok uzun suruyorsa: model ilk kez indiriliyor olabilir.
- `500` hatasi aliyorsaniz: worker loglarini ayni terminalden kontrol edin.
