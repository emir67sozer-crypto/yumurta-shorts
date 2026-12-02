
import os
import base64
from pathlib import Path
from google import genai

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.8-flash-tts"

ROOT = Path(__file__).resolve().parent.parent


def main():
    print("Ses üretimi başlıyor...", flush=True)

    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY bulunamadi!")

    folders = [
        p for p in (ROOT / "stories").iterdir()
        if p.is_dir()
        and p.name != "is-odasi"
        and (p / "voice" / "script.txt").exists()
    ]

    if not folders:
        raise RuntimeError("Hikaye klasoru bulunamadi!")

    story_dir = max(folders, key=lambda p: p.stat().st_mtime)
    voice_dir = story_dir / "voice"

    script = (voice_dir / "script.txt").read_text(
        encoding="utf-8"
    ).strip()

    if not script:
        raise RuntimeError("Hikaye metni bos!")

    print("Hikaye:", story_dir.name, flush=True)
    print("Metin uzunlugu:", len(script), "karakter", flush=True)
    print("Gemini ses istegi gonderiliyor...", flush=True)

    client = genai.Client(
        api_key=API_KEY,
        http_options={
            "api_version": "v1beta",
            "timeout": 300000
        }
    )

    response = client.interactions.create(
        model=MODEL,
        input=[{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": script,
                "annotations": [{
                    "type": "speech_metadata",
                    "style": (
                        "Warm, deep, confident male Turkish narrator. "
                        "Clear Istanbul Turkish, natural fluent pacing, "
                        "expressive storytelling, no robotic pauses."
                    )
                }]
            }]
        }],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [{"voice": "Charon"}]
        }
    )

    print("Gemini yanit verdi. Ses kaydediliyor...", flush=True)

    if not response.output_audio or not response.output_audio.data:
        raise RuntimeError("Gemini ses verisi dondurmedi!")

    audio_data = base64.b64decode(response.output_audio.data)

    output = voice_dir / "voice.wav"
    output.write_bytes(audio_data)

    if not output.exists() or output.stat().st_size == 0:
        raise RuntimeError("Ses dosyasi olusturulamadi!")

    print("SES OLUSTURULDU:", output, flush=True)
    print("Dosya boyutu:", output.stat().st_size, "byte", flush=True)
    print("Hikaye:", story_dir.name, flush=True)


if __name__ == "__main__":
    main()
