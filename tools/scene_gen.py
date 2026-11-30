import os
import re
import json
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def normalize_word(value):
    return re.sub(
        r"[^\w]",
        "",
        str(value).lower().replace("ı", "i")
    )


def latest_story():
    stories = ROOT / "stories"

    folders = [
        p for p in stories.iterdir()
        if p.is_dir()
        and p.name != "is-odasi"
        and (p / "voice" / "words.json").exists()
        and (p / "draft.json").exists()
    ]

    if not folders:
        raise RuntimeError(
            "Hikaye klasoru bulunamadi! "
            "voice/words.json ve draft.json kontrol edin."
        )

    return max(
        folders,
        key=lambda p: (p / "voice" / "words.json").stat().st_mtime
    )


def read_text(path, default=""):
    if not path.exists():
        return default

    return path.read_text(encoding="utf-8")


def collect_words(value, result):
    """
    words.json icindeki farkli veri yapilarindan
    kelimeleri toplar.
    """
    if isinstance(value, dict):
        if isinstance(value.get("word"), str):
            word = normalize_word(value["word"])
            if word:
                result.add(word)
            return

        for key, item in value.items():
            if isinstance(item, dict) and (
                "start" in item or "end" in item
            ):
                word = normalize_word(key)
                if word:
                    result.add(word)

            collect_words(item, result)

    elif isinstance(value, list):
        for item in value:
            collect_words(item, result)

    elif isinstance(value, str):
        word = normalize_word(value)
        if word:
            result.add(word)


def ask_gemini(prompt):
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY bulunamadi!")

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL}:generateContent"
        f"?key={API_KEY}"
    )

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.65,
            "maxOutputTokens": 16000
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=240
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        details = error.read().decode(
            "utf-8",
            errors="replace"
        )
        raise RuntimeError(
            f"Gemini API hatasi ({error.code}): {details}"
        )

    except Exception as error:
        raise RuntimeError(
            f"Gemini istegi basarisiz: {error}"
        )

    candidates = result.get("candidates", [])

    if not candidates:
        raise RuntimeError(
            "Gemini bos cevap verdi: "
            + json.dumps(result, ensure_ascii=False)[:2000]
        )

    parts = candidates[0].get(
        "content", {}
    ).get("parts", [])

    text_parts = [
        part.get("text", "")
        for part in parts
        if part.get("text")
    ]

    code = "\n".join(text_parts).strip()

    if not code:
        raise RuntimeError(
            "Gemini sahne kodu dondurmedi!"
        )

    return code


def extract_code(text):
    text = text.strip()

    match = re.search(
        r"```(?:javascript|js)?\s*(.*?)```",
        text,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return text


def validate_code(code, words):
    required = [
        "export const NAME",
        "export const FPS"
    ]

    for item in required:
        if item not in code:
            raise RuntimeError(
                f"Olusturulan story.js dosyasinda eksik: {item}"
            )

    has_setup = re.search(
        r"export\s+(?:async\s+)?function\s+setup\s*\(|"
        r"export\s+const\s+setup\s*=",
        code
    )

    has_frame = re.search(
        r"export\s+(?:async\s+)?function\s+frame\s*\(|"
        r"export\s+const\s+frame\s*=",
        code
    )

    if not has_setup:
        raise RuntimeError(
            "Gemini setup fonksiyonunu olusturmadi!"
        )

    if not has_frame:
        raise RuntimeError(
            "Gemini frame fonksiyonunu olusturmadi!"
        )

    if "TODO" in code or "PLACEHOLDER" in code:
        raise RuntimeError(
            "Gemini eksik veya taslak kod uretti!"
        )

    # frame(t, ctx) icindeki t saniye cinsinden sayidir.
    # Kelime zamanlari icin t('kelime') kullanilmasi hatalidir.
    bad_time_calls = re.findall(
        r"(?<![\w$.])t\s*\(\s*(['\"])[^'\"\n]*\1",
        code
    )
    if bad_time_calls:
        raise RuntimeError(
            "Gecersiz t('kelime') kullanimi bulundu. "
            "Kelime zamanlari icin W('kelime') kullanilmali."
        )

    setup_match = re.search(
        r"export\s+(?:async\s+)?function\s+setup\s*\(([^)]*)\)",
        code
    )
    if setup_match and setup_match.group(1).strip() != "ctx":
        raise RuntimeError(
            "setup fonksiyonu setup(ctx) olmali; setup(scene, ctx) kullanma."
        )

    available = set()
    collect_words(words, available)

    used_words = re.findall(
        r"\bW\(\s*(['\"])([^'\"\n]*)\1",
        code
    )

    invalid = []

    for _, word in used_words:
        normalized = normalize_word(word)

        if normalized and normalized not in available:
            invalid.append(word)

    if invalid:
        raise RuntimeError(
            "words.json icinde bulunmayan W kelimeleri: "
            + ", ".join(invalid[:20])
        )


def main():
    print("Hikaye klasoru aranıyor...")

    story_dir = latest_story()
    voice_dir = story_dir / "voice"

    print("Hikaye:", story_dir.name)

    script = read_text(
        voice_dir / "script.txt"
    ).strip()

    if not script:
        raise RuntimeError(
            "voice/script.txt bulunamadi veya bos!"
        )

    words_path = voice_dir / "words.json"

    try:
        words = json.loads(
            read_text(words_path)
        )
    except Exception as error:
        raise RuntimeError(
            f"words.json okunamadi: {error}"
        )

    draft = read_text(
        story_dir / "draft.json"
    )

    sample_path = (
        ROOT / "stories" / "is-odasi" / "story.js"
    )

    sample = read_text(sample_path)

    if not sample:
        raise RuntimeError(
            "Orijinal ornek bulunamadi: "
            "stories/is-odasi/story.js"
        )

    skill = read_text(
        ROOT / "SKILL.md"
    )

    style = read_text(
        ROOT / "STIL_KITABI.md"
    )

    print("Gemini sahne kodu hazirliyor...")

    prompt = f"""
Sen, mevcut Yumurta Stili animasyon motoru icin
profesyonel Three.js sahne kodu yazan bir animasyon
yonetmenisin.

GOREVIN:
Asagidaki hikayeyi, anlatilanlarla birebir uyumlu,
hareketli ve sinematik bir animasyona donusturmek.

EN ONEMLI KURAL:
Anlatıcı ne soyluyorsa ekranda onu goster.

- Bir insanin adi gecince o kisiyi goster.
- Bir sehir veya mekan gecince o mekana gec.
- Bir nesne anlatilinca nesneyi yakin planda goster.
- Bir olay anlatilinca olayi hareketli olarak canlandir.
- Anlatilan konu degistiginde sahne ve kamera hedefi de degissin.
- Anlatimla ilgisiz rastgele karakter veya mekan gosterme.

ORNEK:
"Napolyon Fransa'nin basina gecti."
Napolyon'u ve Fransa'yi goster.

"Ordusuyla daglari asti."
Askerlerin daglarda yurudugu hareketli sahneye gec.

"Savas basladi."
Savas alanini, hareket eden askerleri ve doneme uygun
cevreyi goster.

ANIMASYON:
- Karakterler yuruyebilmeli, kosabilmeli, donmeli,
  el-kol hareketi yapabilmeli.
- Nesneler ve cevre hareket etmeli.
- Kamera karakterleri ve olaylari takip etmeli.
- Genis plan, orta plan ve yakin plan kullan.
- Yakin plana girdikten sonra kamerayi dondurup birakma.
- Kamera sonraki anlatilan olaya dogru hareket etsin.
- Sahne gecisleri yumusak ve anlamli olsun.
- Her sahnede farkli kamera hedefleri kullan.
- Gerektiginde su, ates, duman, yagmur, ruzgar gibi
  cevresel hareketler ekle.

ORTAM:
- Bos ve duz arka planlar olusturma.
- On plan, orta plan ve arka plan derinligi kur.
- Doneme, ulkeye ve hikayeye uygun mimari kullan.
- Sokaklar, binalar, daglar, odalar, esyalar ve
  cevre detaylari ekle.
- Isik kaynaklari goruntunun icinde bulunsun.
- Gercekci golgeler ve derinlik hissi olustur.

KARAKTER STILI:
- Orijinal yumurta kafali karakter tasarimini koru.
- Karakterlerin gorunusunu degistirme.
- Konusma balonu veya uydurma diyalog ekleme.
- Hikaye anlatimi dis ses olarak kalacak.

MOTOR KURALLARI:
- Yeni render motoru yazma.
- Orijinal Three.js motorunu kullan.
- Orijinal ornek story.js dosyasindaki importlari,
  fonksiyon yapisini ve API kullanimini incele.
- Ornekte bulunmayan fonksiyon veya metod uydurma.
- Kamera, karakter, isik ve efekt API'lerini
  yalnizca orijinal ornekte kullanildigi sekilde kullan.
- Orijinal karakterleri ve render sistemini koru.
- Kod eksiksiz ve calisabilir olsun.

ZAMAN PARAMETRESI KURALI:
- frame(t, ctx) fonksiyonundaki t bir sayidir.
- frame(t, ctx) icindeki t, saniye cinsinden sayidir; fonksiyon degildir.
- Kodun HICBIR YERINDE t('kelime') veya t("kelime") kullanma.
- Kelime zamanlarini yalnizca W('kelime') veya W("kelime") ile al.
- Kelime zamani icin t adinda baska bir degisken/yardimci fonksiyon tanimlama.
- Ornek dosyadaki const t = W taklidini yapma; dogrudan W('kelime') kullan.
- setup fonksiyonu tam olarak setup(ctx) seklinde tanimlanmalidir.
- setup(scene, ctx) kullanma.

ZORUNLU EXPORTLAR:
export const NAME
export const FPS
export let DUR
export const CUES
export function setup(ctx)
export function frame(t, ctx)

KELIME ZAMANLARI:
- W('kelime') yalnizca words.json icinde bulunan
  kelimeler icin kullanilabilir.
- Kelimeleri Turkce karakterleri dikkate alarak yaz.
- Olmayan kelime icin W() kullanma.
- Her onemli sahne degisimini anlatimdaki uygun
  kelimeye zamanla.

CIKTI:
- Sadece eksiksiz JavaScript kodu ver.
- Markdown aciklamasi yazma.
- Kod blogu disinda metin yazma.
- TODO veya PLACEHOLDER birakma.

HIKAYE METNI:
{script}

HIKAYE TASLAGI:
{draft}

KELIME ZAMANLARI JSON:
{json.dumps(words, ensure_ascii=False)}

ORIJINAL STORY.JS ORNEGI:
{sample}

EK STIL TALIMATLARI:
{skill}

STIL KITABI:
{style}
"""

    response = ask_gemini(prompt)
    code = extract_code(response)

    print("Uretilen kod kontrol ediliyor...")

    validate_code(code, words)

    output_path = story_dir / "story.js"

    output_path.write_text(
        code.rstrip() + "\n",
        encoding="utf-8"
    )

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(
            "story.js dosyasi kaydedilemedi!"
        )

    print("story.js kaydedildi:", output_path)
    print("Dosya boyutu:", output_path.stat().st_size, "byte")
    print("Hikaye sahne kodu hazir!")


if __name__ == "__main__":
    main()
