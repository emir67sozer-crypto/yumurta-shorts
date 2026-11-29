
import os
import json
import re
import urllib.request
import urllib.error
from pathlib import Path

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

ROOT = Path(__file__).resolve().parent.parent


def clean_code(text):
    text = text.strip()
    text = re.sub(r"^```(?:javascript|js)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def generate_scene():
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY bulunamadi!")

    folders = [
        p for p in (ROOT / "stories").iterdir()
        if p.is_dir()
        and p.name != "is-odasi"
        and (p / "draft.json").exists()
        and (p / "voice" / "words.json").exists()
        and (p / "voice" / "env.json").exists()
    ]

    if not folders:
        raise RuntimeError("Hazir hikaye klasoru bulunamadi!")

    story_dir = max(folders, key=lambda p: p.stat().st_mtime)

    script = (story_dir / "voice" / "script.txt").read_text(
        encoding="utf-8"
    )

    words = json.loads(
        (story_dir / "voice" / "words.json").read_text(
            encoding="utf-8"
        )
    )

    draft = json.loads(
        (story_dir / "draft.json").read_text(
            encoding="utf-8"
        )
    )

    sample = (
        ROOT / "stories" / "is-odasi" / "story.js"
    ).read_text(encoding="utf-8")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (ROOT / "STIL_KITABI.md").read_text(encoding="utf-8")

    prompt = f"""
Sen deneyimli bir Three.js animasyon geliştiricisisin.

GÖREV:
Yeni hikaye için tam ve çalışabilir bir story.js dosyası üret.

EN ÖNEMLİ KURAL:
Aşağıdaki orijinal Yumurta Stili örneğini temel al.
Yeni bir render motoru yazma.
Mevcut motorun API'lerini değiştirme.
Yeni kütüphane veya import uydurma.
Örnekteki karakter çizim sistemini, kamera sistemini,
ışıklandırma yaklaşımını ve animasyon tarzını koru.

ORİJİNAL SKILL.md:
{skill}

ORİJİNAL STİL KİTABI:
{style}

ORİJİNAL story.js ÖRNEĞİ:
{sample}

YENİ HİKAYE:
Başlık: {draft.get("title", "")}

Seslendirme metni:
{script}

KELİME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

ZORUNLU KURALLAR:
1. Örnekteki import yollarını ve motor API'lerini koru.
2. NAME değerini "{story_dir.name}" yap.
3. FPS değerini 30 yap.
4. DUR değerini son kelimenin bitiş zamanına göre ayarla.
5. CUES, setup(ctx) ve frame(t, ctx) dışa aktarılmalı.
6. Her görsel hareketi W('kelime', sıra) ile ses zamanına bağla.
7. W fonksiyonunda kullanılacak kelimeler words.json içinde bulunmalı.
8. Karakterler orijinal Toon sistemiyle oluşturulmalı.
9. Kamera sürekli hareket etmeli; orijinal CamPath kullanılmalı.
10. Sahnelerde görünür ışık kaynağı, sıcak-soğuk renk dengesi
    ve gerçek gölgeler bulunmalı.
11. İlk 5 saniyede en az 3 farklı görsel anlatım anı olmalı.
12. Hikayenin farklı bölümleri için farklı mekanlar ve aksiyonlar
    tasarla. Her sahne hikayede anlatılan olayla uyumlu olmalı.
13. Konuşan karakterlerde flap(env, t) kullanılmalı.
14. env verisini örnekteki gibi ctx içinden al.
15. Karakterlerin yüzü ve yumurta kafa tasarımı değiştirilmemeli.
16. Örnekte bulunmayan motor fonksiyonları uydurma.
17. Eksik kod, açıklama veya yer tutucu bırakma.
18. Örnekteki setup ve frame yapısını tam olarak koru.

ÇIKTI:
Yalnızca eksiksiz JavaScript kaynak kodunu döndür.
Markdown kod çiti veya açıklama yazma.
"""

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

    payload = {
        "contents": [{
            "role": "user",
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 8192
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
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(
            "Gemini API hatasi: " +
            error.read().decode("utf-8")
        )

    candidate = result["candidates"][0]
    if candidate.get("finishReason") == "MAX_TOKENS":
        raise RuntimeError(
            "Gemini kodu tamamlayamadi. Cikti sinirina ulasti."
        )

    parts = candidate["content"]["parts"]
    code = clean_code(
        "".join(part.get("text", "") for part in parts)
    )

    required = [
        "export const NAME",
        "export const FPS",
        "export const CUES",
        "setup(",
        "frame("
    ]

    for item in required:
        if item not in code:
            raise RuntimeError(
                f"Uretilen kodda zorunlu bolum eksik: {item}"
            )

    output = story_dir / "story.js"
    output.write_text(code + "\n", encoding="utf-8")

    print("SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
