
import os
import sys
import base64
from pathlib import Path
from google import genai

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.8-flash-tts"

ROOT = Path(__file__).resolve().parent.parent


def main():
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

    client = genai.Client(
    api_key=API_KEY,
    http_options={"api_version": "v1beta"}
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

    audio_data = base64.b64decode(response.output_audio.data)

    output = voice_dir / "voice.wav"
    output.write_bytes(audio_data)

    print("SES OLUSTURULDU:", output)
    print("Hikaye:", story_dir.name)


if __name__ == "__main__":
    main()
