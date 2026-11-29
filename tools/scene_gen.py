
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
    voice_dir = story_dir / "voice"

    script = (voice_dir / "script.txt").read_text(encoding="utf-8")
    words = json.loads((voice_dir / "words.json").read_text(encoding="utf-8"))
    draft = json.loads((story_dir / "draft.json").read_text(encoding="utf-8"))

    sample = (ROOT / "stories" / "is-odasi" / "story.js").read_text(encoding="utf-8")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (ROOT / "STIL_KITABI.md").read_text(encoding="utf-8")

    word_names = []
    if isinstance(words, list):
        for item in words:
            if isinstance(item, dict):
                word = item.get("word") or item.get("text")
                if word:
                    word_names.append(word)
    elif isinstance(words, dict):
        for item in words.values():
            if isinstance(item, dict):
                word = item.get("word") or item.get("text")
                if word:
                    word_names.append(word)

    prompt = f"""
Sen profesyonel bir 3D animasyon yönetmeni ve Three.js geliştiricisisin.

GÖREV:
Hikayeyi orijinal Yumurta Stili motoruyla çalışan animasyonlu story.js dosyasına dönüştür.

ORİJİNAL SKILL:
{skill}

ORİJİNAL STİL KİTABI:
{style}

ORİJİNAL STORY.JS ÖRNEĞİ:
{sample}

HİKAYE:
{draft.get("title", "")}

SESLENDİRME:
{script}

KELİME ZAMANLARI JSON:
{json.dumps(words, ensure_ascii=False)}

KULLANILABİLECEK KELİMELER:
{json.dumps(word_names, ensure_ascii=False)}

ÇOK ÖNEMLİ KELİME KURALI:
- W() fonksiyonunda yalnızca yukarıdaki kelime listesindeki yazımları kullan.
- Kelimeleri kendin yeniden yazma veya düzeltme.
- Türkçe karakterleri kaldırma.
- "komsu" gibi listede olmayan bir kelime üretme.
- Listede "komşu" varsa yalnızca "komşu" yaz.
- Her W() kelimesi listedeki bir kelimeyle birebir eşleşmeli.
- Kelime listesinde bulunmayan kelime için W() çağrısı oluşturma.

KARAKTERLER:
- Orijinal yumurta kafa tasarımını aynen koru.
- Kafa, göz, çizgi kalınlığı ve yüz sistemi değişmesin.
- Karakterleri uygun yerlerde yürüt, koştur, döndür ve eğ.
- Kolları ve elleri olaylara göre hareket ettir.
- Konuşan karakterlerde örnekteki ağız sistemini kullan.

ANİMASYON:
- Karakterler hareketsiz durmasın.
- Objeler ve araçlar gerektiğinde hareket etsin.
- Kapılar açılıp kapansın.
- Hikayeye uygunsa su, ateş, duman, yağmur ve rüzgar kullan.
- Hareketler yumuşak geçişlerle ilerlesin.
- Her önemli olay için farklı hareket oluştur.

KAMERA:
- Karakterleri takip eden kamera hareketleri kullan.
- Yakın ve geniş planları değiştir.
- Önemli anlarda kamerayı karakterlere yaklaştır.
- Sahne geçişlerini akıcı yap.

MEKAN:
- Hikayenin dönemine ve olaylarına uygun özgün mekanlar oluştur.
- Ön plan, orta plan ve arka plan derinliği kullan.
- Işık ve gölgeleri sahneye uygun ayarla.

TEKNİK KURALLAR:
- Yeni render motoru yazma.
- Three.js ve Canvas 2D sistemini koru.
- Örnekte bulunmayan fonksiyon uydurma.
- Örnekteki import ve motor API'lerini kullan.
- setup(ctx) ve frame(t, ctx) yapısını koru.
- Konuşan karakterlerde örnekteki flap(env, t) kullanımını uygula.
- env verisini örnekteki gibi ctx içinden al.
- Hareketleri W('kelime', sıra) ile kelime zamanlarına bağla.
- Eksik kod veya yer tutucu bırakma.

ÇIKTI:
NAME değerini "{story_dir.name}" yap.
FPS değerini 30 yap.
DUR değerini son kelimenin bitiş zamanına göre ayarla.
CUES, setup(ctx) ve frame(t, ctx) dışa aktarılmalı.

Yalnızca eksiksiz JavaScript kaynak kodunu döndür.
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
        raise RuntimeError("Gemini kodu tamamlayamadi. Cikti sinirina ulasti.")

    parts = candidate["content"]["parts"]
    code = clean_code("".join(part.get("text", "") for part in parts))

    required = [
        "export const NAME",
        "export const FPS",
        "export const CUES",
        "setup(",
        "frame("
    ]

    for item in required:
        if item not in code:
            raise RuntimeError(f"Uretilen kodda zorunlu bolum eksik: {item}")

    output = story_dir / "story.js"
    output.write_text(code + "\n", encoding="utf-8")

    print("ANIMASYONLU SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
