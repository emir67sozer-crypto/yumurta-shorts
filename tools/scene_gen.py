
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

    prompt = f"""
Sen deneyimli bir Three.js animasyon yönetmeni ve Yumurta Stili sahne tasarımcısısın.

GÖREV:
Yeni hikâye için eksiksiz ve çalışabilir bir story.js dosyası üret.

EN ÖNEMLİ GÖRSEL KURAL:
Her sahnenin arka planı anlatılan hikâyeyle doğrudan bağlantılı olmalı.
Rastgele, genel veya bütün videolarda tekrar eden mekânlar kullanma.

ORİJİNAL SKILL.md:
{skill}

ORİJİNAL STİL KİTABI:
{style}

ORİJİNAL story.js ÖRNEĞİ:
{sample}

YENİ HİKÂYE:
Başlık: {draft.get("title", "")}

Seslendirme:
{script}

KELİME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

SAHNE TASARIM KURALLARI:

1. Önce hikâyenin dönemini, ülkesini, şehrini, mekânını ve atmosferini analiz et.
2. Her önemli olay için ayrı bir görsel sahne tasarla.
3. Her sahnenin arka planı hikâyeye özel olsun.
4. Tarihî olaylarda döneme uygun mimari, kıyafet ve eşyalar kullan.
5. Deniz olaylarında gemi, liman, deniz ve uygun çevre detayları oluştur.
6. Savaşlarda döneme uygun savaş alanları ve araçlar kullan.
7. Saray olaylarında saray odaları, avlular ve döneme uygun dekorlar kullan.
8. Bilimsel olaylarda laboratuvar ve çalışma alanları oluştur.
9. Hikâyede bulunmayan modern nesneler ekleme.
10. Karakterleri boş bir arka planın önünde bekletme; çevreyle etkileşim kurmalarını sağla.
11. Hikâye ilerledikçe farklı mekânlara ve olaylara geç.
12. İlk 5 saniyede en az 3 farklı görsel anlatım anı oluştur.
13. Kamera hareketlerini ve geçişleri seslendirmeye uygun yap.
14. Anlatılmayan olayları görsel olarak uydurma.

TEKNİK KURALLAR:

1. Yeni render motoru yazma.
2. Three.js ve Canvas 2D sistemini koru.
3. Orijinal yumurta kafa karakter tasarımını değiştirme.
4. Örnekteki import yollarını ve motor API'lerini koru.
5. Örnekte bulunmayan fonksiyonlar uydurma.
6. Orijinal kamera ve ışıklandırma sistemini kullan.
7. Gerçek gölgeler ve görünür ışık kaynakları oluştur.
8. Konuşan karakterlerde flap(env, t) kullan.
9. env verisini örnekteki gibi ctx içinden al.
10. Hareketleri W('kelime', sıra) ile ses zamanlarına bağla.
11. W fonksiyonunda kullanılacak kelimeler words.json içinde bulunmalı.
12. Orijinal setup ve frame yapısını koru.
13. Eksik kod veya yer tutucu bırakma.

ÇIKTI:
NAME değerini "{story_dir.name}" yap.
FPS değerini 30 yap.
DUR değerini son kelimenin bitiş zamanına göre ayarla.
CUES, setup(ctx) ve frame(t, ctx) dışa aktarılmalı.

SON KONTROL:
Her sahnenin hikâyeyle ilişkili olduğunu kontrol et.
Arka planların farklı ve konuya uygun olmasını sağla.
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

    print("SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
