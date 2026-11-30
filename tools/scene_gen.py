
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
            "temperature": 0.2,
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
        raise RuntimeError(
            f"Gemini sahne istegi basarisiz: {exc}"
        )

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
            "Gemini setup fonksiyonunu dogru sekilde uretmedi!"
        )

    if not has_frame:
        raise RuntimeError(
            "Gemini frame fonksiyonunu dogru sekilde uretmedi!"
        )

    if "TODO" in code or "PLACEHOLDER" in code:
        raise RuntimeError(
            "Gemini eksik veya taslak kod uretti!"
        )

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
    words = json.loads(
        read_text(voice_dir / "words.json")
    )
    draft = json.loads(
        read_text(story_dir / "draft.json")
    )

    sample_path = ROOT / "stories" / "is-odasi" / "story.js"

    if not sample_path.exists():
        raise RuntimeError(
            "Orijinal is-odasi/story.js bulunamadi!"
        )

    sample = read_text(sample_path)

    skill_path = ROOT / "SKILL.md"
    style_path = ROOT / "STIL_KITABI.md"

    skill = (
        read_text(skill_path)
        if skill_path.exists()
        else ""
    )

    style = (
        read_text(style_path)
        if style_path.exists()
        else ""
    )

    prompt = f"""
Sen profesyonel bir Three.js animasyon yonetmeni
ve Yumurta Stili sahne kodu yazarısın.

GOREVIN:
Seslendirmeyi olay olay analiz et ve her olay icin
dogru goruntuyu gosteren tam bir story.js kodu uret.

HIKAYE:
{json.dumps(draft, ensure_ascii=False)}

SESLENDIRME:
{script}

KELIME ZAMANLARI:
{json.dumps(words, ensure_ascii=False)}

ORIJINAL MOTOR ORNEGI:
{sample}

MOTOR TALIMATLARI:
{skill}

STIL KITABI:
{style}

COK ONEMLI:
Ornek story.js dosyasindaki setup ve frame fonksiyonlarinin
gercek imzalarini ve kullanimini incele.

Cikti kesinlikle orijinal motorla uyumlu olmali.

ZORUNLU FONKSIYONLAR:
export const NAME
export const FPS
export let DUR
export const CUES
export function setup(scene, ctx)
export function frame(t, ctx)

Bu fonksiyonlari baska isimle yazma.
setup veya frame fonksiyonlarini kesinlikle atlama.

SES VE GORUNTU ESLESMESI:

Anlatici ne soyluyorsa goruntu onu gostermeli.

Bir kisinin adi geciyorsa o kisiyi goster.
Bir sehir adi geciyorsa o sehri goster.
Bir nesne anlatiliyorsa o nesneyi goster.
Bir olay anlatiliyorsa olayin canlandirmasini goster.

Ornek:
"Ordu daglari asti" deniyorsa daglarda ilerleyen orduyu goster.
"Savas basladi" deniyorsa savas alanini goster.
"Kapilar acildi" deniyorsa acilan kapilari goster.

Her anlamli olay icin farkli gorsel hedef olustur.
Olay degisince kamera da yeni olaya gecsin.
Seslendirmede olmayan diyalog ekleme.
Anlatici dis ses olarak kalsin.

KAMERA:

Kamera butun video boyunca hikayeyi takip etsin.
Her olay icin yeni hedef belirle.
Genis, orta ve yakin planlari dengeli kullan.
Yakin plana girdikten sonra orada takili kalma.
Yakin plandan sonra geri acil veya yeni hedefe gec.
Karakterleri ve onemli nesneleri kadrajda tut.
Kamera son sahneye kadar hareket etmeye devam etsin.
Desteksiz kamera fonksiyonu uydurma.
Ornek dosyadaki CamPath kullanimini esas al.

ARKA PLAN:

Her mekan hikayenin donemine uygun olsun.
Bos ve duz arka plan kullanma.
On plan, orta plan ve arka plan derinligi olustur.
Mimari, esya, arac, bitki ve cevre ayrintilari ekle.
Isik kaynaklari ve golgeler kullan.
Her mekan birbirinden farkli gorunsun.

KARAKTERLER:

Orijinal yumurta karakterlerini degistirme.
Kafa, goz, yuz ve vucut tasarimini koru.
Karakterleri yururken, kosarken, donerken ve
anlamli hareket ederken goster.
Rastgele birbirine bakip konusmasinlar.
Yeni diyalog uretme.
Orijinal motorun desteklemedigi fonksiyonlari uydurma.

ANIMASYON:

Nesneler ve cevre hareket etsin.
Olayla ilgili hareketler kelime zamanlarina baglansin.
Ateş, duman, su, yagmur ve ruzgar gibi efektleri
yalnizca hikayeye uygunsa kullan.
Sahneler arasinda anlamli gecisler olsun.

KOD:

Yalnizca tam JavaScript kodu dondur.
Markdown veya aciklama ekleme.
Orijinal import yollarini koru.
Orijinal Three.js motorunu kullan.
Ornek story.js dosyasindaki gercek API'yi kullan.
setup(scene, ctx) ve frame(t, ctx) fonksiyonlarini
eksiksiz yaz.
W('kelime') icinde yalnizca kelime zamanlarinda bulunan
kelimeleri kullan.
TODO veya placeholder birakma.
Kod render motorunda calisabilir olmali.

SIMDI EKSIKSIZ STORY.JS KODUNU URET.
"""

    print("Hikaye:", story_dir.name)
    print("Gemini sahne kodunu hazirliyor...")

    result = ask_gemini(prompt)
    code = extract_code(result)

    validate_code(code, words)

    output_path = story_dir / "story.js"

    output_path.write_text(
        code + "\n",
        encoding="utf-8"
    )

    print("SAHNE KODU OLUSTURULDU:", output_path)
    print("Ses-goruntu eslesmesi kontrol edildi.")


if __name__ == "__main__":
    main()
