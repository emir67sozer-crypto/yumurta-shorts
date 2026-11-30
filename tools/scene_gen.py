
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


def normalize_word(word):
    word = str(word).replace("I", "ı").replace("İ", "i").lower()
    return "".join(c for c in word if c.isalnum())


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
    voice_dir = story_dir / "voice"

    script = (voice_dir / "script.txt").read_text(encoding="utf-8")
    words = json.loads(
        (voice_dir / "words.json").read_text(encoding="utf-8")
    )
    draft = json.loads(
        (story_dir / "draft.json").read_text(encoding="utf-8")
    )

    word_items = words.get("words", []) if isinstance(words, dict) else words

    word_names = [
        item["word"]
        for item in word_items
        if isinstance(item, dict) and item.get("word")
    ]

    if not word_names:
        raise RuntimeError("words.json icinde kelime bulunamadi!")

    sample = (
        ROOT / "stories" / "is-odasi" / "story.js"
    ).read_text(encoding="utf-8")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (ROOT / "STIL_KITABI.md").read_text(encoding="utf-8")

    prompt = f"""
Sen profesyonel bir 3D animasyon yonetmeni ve Three.js gelistiricisisin.

GOREV:
Hikayeyi orijinal Yumurta Stili motoruyla calisan animasyonlu story.js dosyasina donustur.

ORIJINAL SKILL:
{skill}

ORIJINAL STIL KITABI:
{style}

ORIJINAL STORY.JS:
{sample}

HIKAYE:
{draft.get("title", "")}

SESLENDIRME:
{script}

KELIME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

KULLANILABILECEK KELIMELER:
{json.dumps(word_names, ensure_ascii=False)}

KELIME KURALLARI:
- W() icinde yalnizca yukaridaki kelime listesini kullan.
- Kelimeleri listedeki yazimlariyla aynen kopyala.
- Turkce karakterleri degistirme.
- Listede olmayan kelime uretme.
- Her W() kelimesi words.json icinde bulunmali.

KARAKTERLER:
- Orijinal yumurta kafa tasarimini aynen koru.
- Kafa, goz, cizgi kalinligi ve yuz sistemi degismesin.
- Karakterleri yurüt, kostur, dondur ve eg.
- Kol ve el hareketleri ekle.
- Orijinal agiz sistemini kullan.

ANIMASYON:
- Karakterler hareketsiz durmasin.
- Objeler ve araclar hareket etsin.
- Kapilar acilip kapansin.
- Hikayeye uygunsa su, ates, duman, yagmur ve ruzgar kullan.
- Hareketler yumusak gecislerle ilerlesin.

KAMERA:
- Karakterleri takip eden kamera kullan.
- Yakin ve genis planlari degistir.
- Olaylara gore kamera hareketleri olustur.
- Sahne gecislerini akici yap.

MEKAN:
- Her hikayeye ozel ortam olustur.
- Doneme uygun mimari ve dekor kullan.
- On plan, orta plan ve arka plan derinligi olustur.
- Isik ve golgeleri sahneye uygun ayarla.

TEKNIK:
- Yeni render motoru yazma.
- Three.js ve Canvas 2D sistemini koru.
- Ornekte bulunmayan fonksiyon uydurma.
- Orijinal import yollarini ve motor API'lerini kullan.
- setup(ctx) ve frame(t, ctx) yapisini koru.
- Konusan karakterlerde ornekteki flap(env, t) sistemini kullan.
- Hareketleri W('kelime', sira) ile zamanla.
- Eksik kod veya yer tutucu birakma.

CIKTI:
NAME degerini "{story_dir.name}" yap.
FPS degerini 30 yap.
DUR degerini son kelimenin bitis zamanina gore ayarla.
CUES, setup(ctx) ve frame(t, ctx) disari aktarilmali.

Yalnizca eksiksiz JavaScript kaynak kodunu dondur.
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
            "Gemini API hatasi: " + error.read().decode("utf-8")
        )

    candidate = result["candidates"][0]

    if candidate.get("finishReason") == "MAX_TOKENS":
        raise RuntimeError(
            "Gemini kodu tamamlayamadi. Cikti sinirina ulasti."
        )

    code = clean_code(
        "".join(
            part.get("text", "")
            for part in candidate["content"]["parts"]
        )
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
            raise RuntimeError(f"Zorunlu kod bolumu eksik: {item}")

    available = {normalize_word(w) for w in word_names}

    used_words = re.findall(
        r"\bW\(\s*(['\"])([^'\"\n]*)\1",
        code
    )

    missing = sorted({
        word for _, word in used_words
        if normalize_word(word) not in available
    })

    if missing:
        raise RuntimeError(
            "Gecersiz W kelimeleri: " + ", ".join(missing)
        )

    output = story_dir / "story.js"
    output.write_text(code + "\n", encoding="utf-8")

    print("ANIMASYONLU SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Kelime kontrolu basarili.")
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
