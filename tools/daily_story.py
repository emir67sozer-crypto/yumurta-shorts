Gemini hikaye uretici
import os
import json
import re
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

# Gemini ayarlari
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

ROOT = Path(__file__).resolve().parent.parent


def slugify(text):
    replacements = {
        "ç": "c", "ğ": "g", "ı": "i",
        "ö": "o", "ş": "s", "ü": "u"
    }
    text = text.lower()
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:45]


def generate_story():
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY bulunamadi!")

    prompt = """
Türkiye ve dünya tarihinden şaşırtıcı, gerçek bir olay seç.
Bu olay için yumurta kafalı karakterlerle anlatılabilecek
30-45 saniyelik Türkçe YouTube Shorts hikâyesi hazırla.

HİKÂYE KURALLARI:
- Yaklaşık 85-115 kelime olsun.
- İlk cümle güçlü bir paradoks veya merak uyandıran kanca olsun.
- İkinci bölümde mutlaka "Bakın," kullan.
- Bir kişinin itirazı veya kısa bir diyalog bulunsun.
- Olayın fiziksel veya sosyal mekanizmasını açıkla.
- Günlük hayattan bir benzetme kullan.
- Son cümle akılda kalıcı bir vuruş olsun.
- Kolay seslendirilebilen, doğal Türkçe kullan.
- Uydurma tarih, kişi, alıntı veya kesin bilgi kullanma.
- Kaynak konusunda emin değilsen bunu açıkça belirt.
- Kaynak URL'lerini doğrulanmış gibi gösterme;
  bunlar kontrol edilmesi gereken aday kaynaklardır.

YALNIZCA geçerli JSON döndür. Markdown kullanma.
Şu yapıyı kullan:

{
  "title": "Hikayenin başlığı",
  "script": "Seslendirilecek tam metin",
  "facts": [
    {
      "claim": "Kontrol edilmesi gereken bilgi",
      "source_name": "Kaynak adı",
      "source_url": "Kaynak adresi",
      "confidence_note": "Bilginin güvenilirliği hakkında not"
    }
  ],
  "description": "YouTube açıklaması"
}
"""

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json"
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": API_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8")
        raise RuntimeError(f"Gemini API hatasi: {details}")

    parts = result["candidates"][0]["content"]["parts"]
    answer = "".join(part.get("text", "") for part in parts)

    story = json.loads(answer)

    title = story["title"].strip()
    script = story["script"].strip()
    facts = story.get("facts", [])
    description = story.get("description", "")

    word_count = len(script.split())

    if not 75 <= word_count <= 125:
        raise RuntimeError(
            f"Hikaye uzunlugu uygun degil: {word_count} kelime."
        )

    date = datetime.now(
        ZoneInfo("Europe/Istanbul")
    ).strftime("%Y-%m-%d")

    folder_name = f"{date}-{slugify(title)}"
    story_dir = ROOT / "stories" / folder_name

    # Aynı klasörün üzerine yazma.
    counter = 2
    while story_dir.exists():
        story_dir = ROOT / "stories" / f"{folder_name}-{counter}"
        counter += 1

    voice_dir = story_dir / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)

    # Seslendirme metni
    (voice_dir / "script.txt").write_text(
        script + "\n",
        encoding="utf-8"
    )

    # Kaynakları kontrol edilecek hikaye dosyası
    lines = [
        f"# {title}",
        "",
        "## Hikaye",
        "",
        script,
        "",
        "## Olgular ve aday kaynaklar",
        "",
        "> Bu kaynaklar yayın öncesinde ayrıca doğrulanmalıdır.",
        ""
    ]

    for fact in facts:
        lines.extend([
            f"### {fact.get('claim', 'Bilgi')}",
            f"- Kaynak: {fact.get('source_name', 'Belirtilmedi')}",
            f"- Adres: {fact.get('source_url', 'Belirtilmedi')}",
            f"- Not: {fact.get('confidence_note', 'Kontrol edilmeli')}",
            ""
        ])

    lines.extend([
        "## YouTube açıklaması",
        "",
        description,
        ""
    ])

    (story_dir / "SCRIPT.md").write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    (story_dir / "draft.json").write_text(
        json.dumps(story, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("HIKAYE HAZIRLANDI")
    print("Baslik:", title)
    print("Kelime:", word_count)
    print("Klasor:", story_dir.relative_to(ROOT))


if __name__ == "__main__":
    generate_story()
