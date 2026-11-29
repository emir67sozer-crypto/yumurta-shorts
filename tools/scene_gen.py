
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
    Bütün sahne talimatları burada...
    Yalnızca eksiksiz JavaScript kaynak kodunu döndür.
    """

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

GÖREV:
Yeni hikâyeyi analiz et ve hikâyeye özel, eksiksiz,
çalışabilir bir story.js dosyası üret.

EN ÖNEMLİ KURAL:
Her videonun arka planı anlatılan hikâyeyle doğrudan
bağlantılı olmalı. Genel, rastgele veya sürekli aynı
mekânı kullanan sahneler oluşturma.

ORİJİNAL SKILL.md:
{skill}

ORİJİNAL STİL KİTABI:
{style}

ORİJİNAL story.js ÖRNEĞİ:
{sample}

YENİ HİKÂYE:
Başlık: {draft.get("title", "")}

Seslendirme metni:
{script}

KELİME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

SAHNE TASARIMI KURALLARI:

1. Önce hikâyenin geçtiği dönemi, ülkeyi, şehri,
mekânı ve olayın atmosferini analiz et.

2. Her önemli olay için ayrı bir görsel sahne tasarla.

3. Arka planlar hikâyeye özel olsun.
Örneğin:
- Tarihî olaylarda döneme uygun mimari.
- Deniz olaylarında gemiler, limanlar ve deniz.
- Savaşlarda döneme uygun savaş alanları.
- Saray olaylarında saray odaları ve avlular.
- Bilimsel olaylarda laboratuvar ve çalışma alanları.

4. Aynı arka planı bütün video boyunca kullanma.
Hikâyenin gelişimine göre farklı mekânlara geç.

5. Her sahnede hikâyede anlatılan olaya uygun
nesneler, mobilyalar, araçlar ve çevre detayları kullan.

6. Mekânların dönemine aykırı modern nesneler kullanma.

7. Karakterlerin bulunduğu ortamla etkileşimini göster.
Sadece boş bir arka planın önünde durmasınlar.

8. İlk 5 saniyede en az 3 farklı görsel anlatım anı oluştur.

9. Kamera hareketleri, yakınlaşmalar, uzaklaşmalar
ve sahne geçişleri hikâyenin temposuna uygun olsun.

10. Görsel anlatım seslendirmedeki olaylarla tam uyumlu olsun.
Anlatılmayan olayları görsel olarak uydurma.

ORİJİNAL TEKNİK SİSTEM KURALLARI:

1. Yeni render motoru yazma.
2. Three.js ve Canvas 2D sistemini koru.
3. Orijinal karakter çizim sistemini değiştirme.
4. Örnekteki import yollarını ve motor API'lerini koru.
5. Örnekte bulunmayan fonksiyonlar uydurma.
6. Orijinal kamera ve ışıklandırma sistemini kullan.
7. Gerçekçi gölgeler ve görünür ışık kaynakları oluştur.
8. Karakterlerin yumurta kafa tasarımını değiştirme.
9. Konuşan karakterlerde flap(env, t) kullan.
10. env verisini örnekteki gibi ctx içinden al.
11. Her hareketi W('kelime', sıra) ile ses zamanına bağla.
12. Kullanılan kelimeler words.json içinde bulunmalı.
13. Kamera hareketleri sürekli ve akıcı olmalı.
14. Sahne geçişlerinde görsel devamlılığı koru.
15. Kodda eksik bölüm veya yer tutucu bırakma.

ÇIKTI KURALLARI:

- NAME değerini "{story_dir.name}" yap.
- FPS değerini 30 yap.
- DUR değerini son kelimenin bitiş zamanına göre ayarla.
- CUES, setup(ctx) ve frame(t, ctx) dışa aktarılmalı.
- Orijinal örneğin kod yapısını koru.
- Eksiksiz JavaScript kodu üret.

SON KONTROL:
Kod üretmeden önce her sahnenin hikâyeyle ilişkisini kontrol et.
Arka planların birbirinden farklı ve konuya uygun olduğundan emin ol.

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
