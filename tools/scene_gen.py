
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
    words = json.loads(
        (voice_dir / "words.json").read_text(encoding="utf-8")
    )
    draft = json.loads(
        (story_dir / "draft.json").read_text(encoding="utf-8")
    )

    sample = (
        ROOT / "stories" / "is-odasi" / "story.js"
    ).read_text(encoding="utf-8")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (ROOT / "STIL_KITABI.md").read_text(encoding="utf-8")

    prompt = f"""
Sen profesyonel bir 3D animasyon yönetmeni,
Three.js geliştiricisi ve Yumurta Stili uzmanısın.

GÖREV:
Verilen hikayeyi gerçek bir animasyon filmi gibi
hissettiren eksiksiz bir story.js dosyasına dönüştür.

ORİJİNAL SKILL:
{skill}

ORİJİNAL STİL KİTABI:
{style}

ORİJİNAL STORY.JS:
{sample}

HİKAYE:
{draft.get("title", "")}

SESLENDİRME:
{script}

KELİME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

KARAKTER TASARIMI:
1. Orijinal yumurta kafa karakter tasarımını aynen koru.
2. Kafa şekli, gözler, çizgi kalınlığı ve karakter stili değişmesin.
3. Karakterler sahnelerde hareketsiz durmasın.
4. Uygun yerlerde yürüme, koşma, dönme ve eğilme hareketleri kullan.
5. Kolları ve elleri olaylara göre hareket ettir.
6. Konuşan karakterlerin ağız hareketleri sesle uyumlu olsun.
7. Duyguları beden dili ve orijinal yüz sistemiyle anlat.

ANİMASYON:
1. Her önemli olay için farklı hareket tasarla.
2. Karakterlerin birbirleriyle etkileşmesini sağla.
3. Objeler gerektiğinde hareket etsin.
4. Kapılar açılıp kapansın.
5. Gemiler, arabalar ve diğer araçlar hareket etsin.
6. Hikayeye uygunsa su, ateş, duman, yağmur ve rüzgar animasyonları kullan.
7. Arka planlar statik bir resim gibi kalmasın.
8. Her hareketin başlangıç, gelişme ve bitiş aşaması olsun.
9. Animasyonlar ani sıçramalar yerine yumuşak geçişlerle ilerlesin.

SİNEMATİK KAMERA:
1. Kamerayı hikayenin anlatımına göre hareket ettir.
2. Karakterleri takip eden kamera hareketleri kullan.
3. Önemli anlarda yakın plan çekimler yap.
4. Mekanı göstermek için geniş planlar kullan.
5. Gerektiğinde kamera karakterlerin çevresinde dönsün.
6. Olayın gerilimine uygun kamera hareketleri oluştur.
7. Sahne geçişleri akıcı olsun.
8. Kamerayı bütün video boyunca sabit bırakma.

MEKAN VE ARKA PLAN:
1. Her hikayeye özel mekanlar oluştur.
2. Döneme uygun mimari ve dekor kullan.
3. Aynı arka planı sürekli tekrar etme.
4. Karakterlerin çevreyle etkileşmesini sağla.
5. Mekanın derinliğini ön plan, orta plan ve arka planla oluştur.
6. Işık ve gölgeler sahneye uygun olsun.

VİDEO ANLATIMI:
1. İlk 3 saniyede dikkat çekici bir görsel olay göster.
2. İlk 5 saniyede en az 3 görsel anlatım anı oluştur.
3. Seslendirmedeki önemli kelimelerle hareketleri eşleştir.
4. Her sahne bir önceki sahnenin devamı gibi hissettirsin.
5. Hikayenin sonuna doğru görsel etkiyi artır.
6. Gereksiz hareketsiz bekleme süreleri bırakma.

TEKNİK KURALLAR:
1. Yeni render motoru yazma.
2. Three.js ve Canvas 2D sistemini koru.
3. Örnekteki import yollarını ve motor API'lerini kullan.
4. Örnekte bulunmayan fonksiyonlar uydurma.
5. Orijinal karakter oluşturma sistemini koru.
6. Orijinal kamera sistemini koru.
7. Konuşan karakterlerde flap(env, t) kullan.
8. env verisini örnekteki gibi ctx içinden al.
9. Hareketleri W('kelime', sıra) ile ses zamanlarına bağla.
10. Kullanılan kelimeler words.json içinde bulunmalı.
11. setup(ctx) ve frame(t, ctx) yapısını koru.
12. Eksik kod veya yer tutucu bırakma.

ÇIKTI:
NAME değerini "{story_dir.name}" yap.
FPS değerini 30 yap.
DUR değerini son kelimenin bitiş zamanına göre ayarla.
CUES, setup(ctx) ve frame(t, ctx) dışa aktarılmalı.

SON KONTROL:
Kodun gerçekten animasyon ürettiğini kontrol et.
Sadece hareket ediyormuş gibi görünen sabit sahneler üretme.
Her hareketi mevcut motorun desteklediği API'lerle oluştur.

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

    print("ANIMASYONLU SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
