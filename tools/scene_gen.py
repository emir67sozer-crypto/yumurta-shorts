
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
    env = json.loads(
        (voice_dir / "env.json").read_text(encoding="utf-8")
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

GOREVIN:
Hikayeyi orijinal Yumurta Stili motoruyla calisan,
sinematik, dolu mekanli ve karakter etkilesimi guclu
bir animasyonlu story.js dosyasina donusturmek.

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

SES ZARFI:
{json.dumps(env, ensure_ascii=False)}

KULLANILABILECEK KELIMELER:
{json.dumps(word_names, ensure_ascii=False)}

==================================================
1. ORIJINAL YUMURTA KARAKTERLERI
==================================================

- Orijinal yumurta kafa tasarimini aynen koru.
- Kafa, goz, yuz, agiz ve plum cizgilerini degistirme.
- Orijinal Canvas 2D karakter sistemini kullan.
- Karakterleri baska bir cizim stiline donusturme.
- Karakterler her zaman sahnenin ana odagi olsun.
- Karakterler arka planda kucuk ve onemsiz kalmasin.

==================================================
2. KADRAJ VE KAFA KESILMESI SORUNU
==================================================

BU BOLUM COK ONEMLI.

Hicbir karakterin kafasi, govdesi veya ayaklari
kamera kadrajinin disinda kalmamali.

Her sahnede:
- Karakterin kafasinin ustunde bosluk birak.
- Karakterin ayaklarini kadraj icinde tut.
- Karakterin govdesini kesme.
- Kamera karaktere gereksiz yakinlasmasin.
- Kamera hareketlerinde karakteri kadrajda takip et.
- Kamera hizli hareket ettiginde karakteri kaybetme.
- Yakin planlarda bile yumurta kafasini tamamen goster.
- Karakterler ekranin on planinda ve net gorunsun.

Kamera kadrajinda guvenli alan kullan.
Karakterler ekranin orta bolgesinde kalmali.
Karakterlerin goruntudeki boyutu sahneye gore dengeli olmali.

Birden fazla karakter varsa hepsini kadraja sigdir.
Bir karakteri gostermek icin digerinin kafasini kesme.

Karakterler on planda olmali ancak arka planin gorunmesini
engelleyecek kadar kamerayi doldurmamali.

==================================================
3. DOLU VE DETAYLI ARKA PLAN
==================================================

Bos, duz veya anlamsiz arka plan kullanma.

Her mekanda:
- Doneme uygun mimari.
- Duvarlar ve zemin.
- Kapi ve pencereler.
- Mobilyalar ve donem esyalari.
- Sokak detaylari.
- Uzakta binalar veya dogal manzara.
- On plan, orta plan ve arka plan derinligi.
- Hikayeye uygun cevre nesneleri.

bulunmali.

Arka plan sadece renkli bir duvar olmasin.
Mekanin neresi oldugu ilk bakista anlasilsin.

Her hikaye icin en az 3 birbirinden farkli mekan olustur.
Bu mekanlar yalnizca kamera acisi degiserek olusmus gibi gorunmemeli.

Karakterler her zaman on planda kalmali.
Arka plan karakterlerle rekabet etmemeli ama bos da olmamali.

==================================================
4. KARAKTERLERIN BIRBIRLERIYLE ETKILESIMI
==================================================

Karakterler birbirlerinden bagimsiz hareket eden
kuklalar gibi gorunmemeli.

Ayni sahnede iki veya daha fazla karakter varsa:
- Birbirlerine dogru donsunler.
- Konustuklari kisiye baksinlar.
- Dinleyen karakter tepki versin.
- Gerektiginde baslarini cevirsinler.
- El ve kol hareketleriyle tepki gostersinler.
- Birbirlerine yaklassinlar veya uzaklassinlar.
- Olayi birlikte takip etsinler.
- Birbirlerinin hareketlerine karsilik versinler.

Bir karakter bir sey gosteriyorsa diger karakter
gosterdigi nesneye veya yone baksin.

Bir karakter korkuyorsa digeri bunu fark edip tepki versin.
Bir karakter bir nesneye uzaniyorsa digeri onu izlesin.

Karakterler arasinda anlamsiz ve rastgele hareket olmasin.

==================================================
5. KONUSMA VE SESLENDIRME
==================================================

Seslendirme ana anlaticinin sesi olarak kalmali.

Hikayede bulunmayan yeni diyaloglar uretme.
Karakterlere rastgele konusma atama.
Anlaticinin her cumlesini karakterler birbirleriyle
konusuyormus gibi canlandirma.

Hikayede dogrudan konusma varsa:
- Konusan karakter digerine donsun.
- Dinleyen karakter ona baksin.
- Dinleyen karakter tepki versin.
- Konusan karakterin agiz hareketi uygun zamanlansin.

Hikayede dogrudan diyalog yoksa karakterler
konusuyormus gibi agiz hareketi yapmasin.

Anlatici sesi dis ses olarak dusunulmeli.
Karakterler bu anlatimi beden dilleriyle canlandirmali.

==================================================
6. KARAKTER HAREKETLERI
==================================================

Hikayeye uygun hareketler kullan:
- Yurume.
- Kosma.
- Durma.
- Saga ve sola donme.
- Birbirine bakma.
- El sallama.
- Isaret etme.
- Nesne tutma.
- Nesneye uzanma.
- Egilme.
- Sasirma.
- Korkma.
- Sevinme.
- Geri cekilme.
- Bir nesneyi inceleme.

Hareketler keskin ve rastgele degil,
yumusak ve dogal gecislerle yapilmali.

==================================================
7. GERCEK MOTOR API'LERI
==================================================

Orijinal dosyadaki gercek API kullanimini esas al.

Toon:
- new Toon(look, scene)
- toon.place(x, y, z, cam, tint, scale, pitch)
- toon.draw(properties)
- toon.hide()
- toon.show()
- toon.toWorld(dx, y)
- toon.shoulder(side)

Arm3D:
- new Arm3D(scene, toon)
- arm.set(side, hand, options)
- arm.hide()

CamPath:
- new CamPath(keys, options)
- cameraPath.apply(cam, t)

Bu fonksiyonlarin parametrelerini orijinal ornek
dosyadaki kullanimla uyumlu tut.

Orijinal dosyada bulunmayan fonksiyon uydurma.
Yeni import veya yeni render motoru yazma.

==================================================
8. KAMERA HAREKETLERI
==================================================

Kamera karakterleri takip etmeli.

- Genis plan.
- Orta plan.
- Yakin plan.
- Karakter takibi.
- Mekan gecisi.
- Yumusak kamera kaymasi.
- Olay aninda kontrollu yakinlasma.
- Gerektiginde hizli whip gecisi.

Kamera karakterlerin kafasini kesmemeli.
Kamera karakterleri arkasinda birakmamali.
Kamera hareket ederken on plandaki karakterler
gorunur kalmali.

==================================================
9. CEVRE HAREKETLERI
==================================================

Hikayeye uygunsa:
- Hareketli araclar.
- Acilip kapanan kapilar.
- Sallanan bayraklar.
- Akan su.
- Dalgalanan deniz.
- Alev ve duman.
- Yagmur ve kar.
- Ucan kuslar.
- Hareket eden insanlar.
- Hareketli esyalar.

kullan.

Efektler hikayeyi desteklesin.
Her sahneye gereksiz efekt ekleme.

==================================================
10. ISIK VE GOLGE
==================================================

- Sahneye uygun gorunur isik kaynaklari kullan.
- Sicak ve soguk renkleri dengeli kullan.
- Gercek cast shadow kullan.
- Ortam derinligini koru.
- Orijinal bloom ve post-processing sistemini koru.

==================================================
11. KELIME ZAMANLARI
==================================================

W() icinde yalnizca su kelimeleri kullan:

{json.dumps(word_names, ensure_ascii=False)}

- Kelimeleri aynen kopyala.
- Turkce karakterleri degistirme.
- Listede olmayan kelime kullanma.
- W('kelime', sira) seklini kullan.
- Animasyon olaylarini seslendirmeye gore zamanla.

==================================================
12. TEKNIK ZORUNLULUKLAR
==================================================

- Orijinal render motorunu koru.
- Three.js ve Canvas 2D sistemini koru.
- Orijinal import yollarini kullan.
- setup(ctx) ve frame(t, ctx) yapisini koru.
- Eksik kod birakma.
- TODO veya yer tutucu birakma.
- Butun mekanlari gercekten olustur.
- Tum hareketleri frame(t, ctx) icinde guncelle.
- Kodun tamamini tek dosyada ver.

==================================================
13. SON KONTROL
==================================================

Kodunu dondurmeden once kontrol et:

1. En az 3 farkli ve dolu mekan var mi?
2. Karakterlerin kafasi ve govdesi kadrajda mi?
3. Karakterler on planda mi?
4. Arka planlar bos mu degil mi?
5. Birden fazla karakter varsa birbirleriyle etkilesiyor mu?
6. Dinleyen karakter tepki veriyor mu?
7. Senaryoda olmayan diyalog eklenmis mi?
8. Kamera karakterleri takip ediyor mu?
9. Orijinal yumurta tasarimi korunmus mu?
10. Tum W() kelimeleri mevcut mu?

NAME:
"{story_dir.name}"

FPS:
30

DUR:
Son kelimenin bitis zamanina uygun olsun.

Cikti olarak eksiksiz JavaScript kaynak kodu ver.
Yalnizca kod dondur.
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
            raise RuntimeError(
                f"Zorunlu kod bolumu eksik: {item}"
            )

    if "TODO" in code or "PLACEHOLDER" in code:
        raise RuntimeError("Eksik veya yer tutucu kod bulundu!")

    available = {
        normalize_word(w)
        for w in word_names
    }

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

    print("GELISTIRILMIS SINEMATIK SAHNE OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Kelime kontrolu basarili.")
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
