
import os
import re
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def normalize_word(value):
    return re.sub(
        r"[^\wçğıöşüÇĞİÖŞÜ]",
        "",
        value.lower(),
        flags=re.UNICODE
    )


def latest_story():
    folders = [
        p for p in (ROOT / "stories").iterdir()
        if p.is_dir()
        and p.name != "is-odasi"
        and (p / "voice" / "words.json").exists()
        and (p / "draft.json").exists()
    ]

    if not folders:
        raise RuntimeError("Hikaye klasoru bulunamadi!")

    return max(folders, key=lambda p: p.stat().st_mtime)


def read_text(path):
    return path.read_text(encoding="utf-8")


def ask_gemini(prompt):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + MODEL
        + ":generateContent?key="
        + API_KEY
    )

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.35,
            "responseMimeType": "text/plain"
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Gemini sahne istegi basarisiz: {exc}")

    try:
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        raise RuntimeError(
            "Gemini gecerli sahne kodu dondurmedi: "
            + json.dumps(result, ensure_ascii=False)[:2000]
        )


def extract_code(text):
    match = re.search(
        r"```(?:javascript|js)?\s*(.*?)```",
        text,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return text.strip()


def validate_code(code, words):
    required = [
        "export const NAME",
        "export const FPS",
        "export function setup",
        "export function frame"
    ]

    for item in required:
        if item not in code:
            raise RuntimeError(
                f"Olusturulan story.js dosyasinda eksik: {item}"
            )

    if "TODO" in code or "PLACEHOLDER" in code:
        raise RuntimeError("Gemini eksik veya taslak kod uretti!")

    used_words = re.findall(
        r"\bW\(\s*(['\"])([^'\"\n]*)\1",
        code
    )

    available = {
        normalize_word(str(item.get("word", "")))
        for item in words
    }

    invalid = []

    for _, word in used_words:
        if normalize_word(word) not in available:
            invalid.append(word)

    if invalid:
        raise RuntimeError(
            "Gecersiz W kelimeleri: "
            + ", ".join(invalid[:20])
        )


def main():
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY bulunamadi!")

    story_dir = latest_story()
    voice_dir = story_dir / "voice"

    script = read_text(voice_dir / "script.txt")
    words = json.loads(read_text(voice_dir / "words.json"))
    draft = json.loads(read_text(story_dir / "draft.json"))

    sample_path = ROOT / "stories" / "is-odasi" / "story.js"
    sample = read_text(sample_path)

    skill_path = ROOT / "SKILL.md"
    style_path = ROOT / "STIL_KITABI.md"

    skill = read_text(skill_path) if skill_path.exists() else ""
    style = read_text(style_path) if style_path.exists() else ""

    word_list = json.dumps(
        words,
        ensure_ascii=False
    )

    prompt = f"""
Sen profesyonel bir Three.js animasyon yonetmeni ve
Yumurta Stili sahne kodu yazari olarak calisiyorsun.

GOREVIN:
Asagidaki Turkce seslendirmeyi gercek bir animasyon filmine
donusturen eksiksiz story.js kodu yazmak.

HIKAYE:
{json.dumps(draft, ensure_ascii=False)}

SESLENDIRME:
{script}

KELIME ZAMANLARI:
{word_list}

ORIJINAL MOTOR ORNEGI:
{sample}

MOTOR TALIMATLARI:
{skill}

STIL KITABI:
{style}

EN ONEMLI KURAL — SES ILE GORUNTU ESLESMESI:

Goruntu, anlatilan seyden bagimsiz hareket etmeyecek.

Her anlamli cumleyi veya olay degisimini analiz et.

Her olay icin sunlari belirle:
- Anlatilan kisi kim?
- Anlatilan yer neresi?
- Anlatilan nesne ne?
- O anda hangi eylem gerceklesiyor?
- Izleyici tam olarak neyi gormeli?
- Kamera nereye bakmali?

Anlatici bir kisinin adini soyluyorsa o kisiyi goster.
Bir sehirden bahsediyorsa o sehri goster.
Bir savastan bahsediyorsa savas alanini goster.
Bir gemiden bahsediyorsa gemiyi goster.
Bir nesnenin kullanilmasini anlatiyorsa nesnenin kullanildigi
eylemi canlandir.

ORNEK:
"Napolyon Fransa'nin basina gecti."
Napolyon ve donemin Fransa'sini gosteren sahne.

"Ordusuyla daglari asti."
Daglardan ilerleyen ordu, yuruyen askerler ve hareketli kamera.

"Savas basladi."
Savas alanina gecis, hareket eden askerler ve cevre.

"Sonunda yenildi."
Yenilgi anini gosteren anlamli bir sahne.

Bu ornekleri hikayeye kopyalama.
Gercek hikayenin kendi olaylarini uygula.

SAHNE PLANLAMA:

- Hikayeyi anlamli olay bolumlerine ayir.
- Her bolum icin farkli bir gorsel hedef belirle.
- Olay degistiginde kamera ve gorsel odak da degissin.
- Ayni sahneyi sadece farkli kamera acilariyla tekrar etme.
- Gerekiyorsa yeni mekanlar ve yeni arka planlar olustur.
- Seslendirmedeki onemli isimleri ve nesneleri gorsel olarak
  karsiliksiz birakma.
- Anlatilan olay ile goruntu arasinda dogrudan bag kur.

KAMERA:

- Kamera hikayeyi takip etsin.
- Her onemli olay icin yeni bir kamera hedefi olustur.
- Genis plan, orta plan ve yakin planlari dengeli kullan.
- Yakin plana girdikten sonra kamerayi orada birakma.
- Her yakin planin ardindan yeni hedefe gec veya geri acil.
- Kamera hareketleri yumusak ve surekli olsun.
- Kamera karakteri, nesneyi veya eylemi kadrajda tutsun.
- Video boyunca tek bir noktaya bakma.
- Son sahneye kadar kamera hareketi ve olay degisimi devam etsin.
- Kadraj karakterlerin basini, ayaklarini veya onemli nesneleri
  kesmesin.
- Kamera hedefleri hikayede gercekten bulunan nesneler olsun.
- Desteksiz veya var olmayan API fonksiyonlari uydurma.

ARKA PLAN:

- Her mekan hikayenin donemine ve cografyasina uygun olsun.
- Bos, duz ve anlamsiz arka plan kullanma.
- On plan, orta plan ve arka plan derinligi olustur.
- Mimari, mobilya, araclar, bitkiler, dekorasyon ve cevre
  ayrintilarini olayla uyumlu kullan.
- Isik kaynaklari goruntude gorulebilsin.
- Gercekci golgeler ve derinlik hissi olustur.
- Mekanlar birbirinin kopyasi olmasin.
- Tarihi olaylarda modern nesneler kullanma.
- Arka plan sadece dekor olmasin; hikayeyi desteklesin.

KARAKTERLER:

- Orijinal yumurta karakter tasarimini kesinlikle degistirme.
- Yeni yuz, kafa, goz veya vucut stili uretme.
- Karakterleri hikayeye uygun kiyafet ve aksesuarlarla kullan.
- Karakterler yuruyebilsin, kosabilsin, donebilsin ve
  elleriyle anlamli hareketler yapabilsin.
- Bir karakterin anlattigi veya yaptigi sey gorselde gorunsun.
- Karakterler rastgele birbirine bakip konusmasin.
- Seslendirme disinda yeni diyalog uretme.
- Anlaticinin sesi dis ses olarak kalsin.
- Karakterlerin agiz hareketlerini yalnizca orijinal motorun
  destekledigi sekilde kullan.

ANIMASYON:

- Karakterler ve cevre donuk bir fotograf gibi kalmasin.
- Olayla ilgili nesneler hareket etsin.
- Gerektiginde ates, duman, su, yagmur, ruzgar ve isik
  hareketleri kullan.
- Hareketler seslendirmedeki olaylarla zamanlansin.
- Sahne gecisleri ani ve anlamsiz olmasin.
- Her sahnede izleyiciye yeni bir bilgi veya goruntu ver.

KOD KURALLARI:

- Yalnizca eksiksiz JavaScript story.js kodu dondur.
- Markdown aciklamasi veya kod blogu kullanma.
- Orijinal Three.js motorunu kullan.
- Orijinal import yollarini ve desteklenen modulleri koru.
- Ornek story.js dosyasindaki gercek API kullanimlarini incele.
- Bilmedigin fonksiyonlari uydurma.
- setup(scene, ctx) ve frame(t, ctx) yapisini koru.
- NAME, FPS, DUR ve CUES tanimlarini eksiksiz yaz.
- Kelime zamanlamalari icin W('kelime') kullan.
- W icinde yalnizca kelime zamanlari listesinde bulunan
  kelimeleri kullan.
- Kodda TODO veya placeholder birakma.
- Animasyon zamanini seslendirme suresiyle uyumlu tut.
- Her sahne ve kamera hareketi frame(t, ctx) icinde
  dogru zamanda guncellenmeli.
- Kod orijinal render motoruyla calismali.

SIMDI TAM VE CALISIR STORY.JS KODUNU URET.
"""

    print("Hikaye:", story_dir.name)
    print("Gemini sahne ve kamera planini hazirliyor...")

    result = ask_gemini(prompt)
    code = extract_code(result)

    validate_code(code, words)

    output_path = story_dir / "story.js"
    output_path.write_text(code + "\n", encoding="utf-8")

    print("SAHNE KODU OLUSTURULDU:", output_path)
    print("Ses-goruntu eslesmesi ve kamera kurallari uygulandi.")


if __name__ == "__main__":
    main()
