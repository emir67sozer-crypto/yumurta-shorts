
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
Verilen hikayeyi orijinal Yumurta Stili motoruyla calisan,
sinematik ve hareketli bir story.js dosyasina donusturmek.

ORIJINAL SKILL:
{skill}

ORIJINAL STIL KITABI:
{style}

ORIJINAL STORY.JS ORNEGI:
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
1. GORSEL STIL
==================================================

- Orijinal Yumurta Stili tasarimini aynen koru.
- Yumurta kafa, gozler, yuz, agiz ve plum cizgileri degismeyecek.
- Karakterler beyaz yumurta kafali olacak.
- 2D Canvas karakterleri 3D dunyada kullan.
- Three.js ortamini koru.
- Gercekci isik, golge, derinlik ve doku kullan.
- Yeni bir karakter tasarim sistemi olusturma.
- Orijinal karakterleri baska bir stile donusturme.

==================================================
2. MEKAN VE SAHNELER
==================================================

Hikayeyi tek bir mekanda anlatma.

Hikayenin olaylarina gore EN AZ 3 FARKLI MEKAN olustur.

Ornek:
- Bir tarihi olayda: saray, sokak, savas alani.
- Bir bilim hikayesinde: laboratuvar, calisma odasi, deney alani.
- Bir kesif hikayesinde: gemi, kiyı, yeni kesfedilen yer.

Bu mekanlar birbirinden gorunur sekilde farkli olmali.

Her mekan icin:
- Farkli mimari ve dekor.
- Farkli zemin ve duvar yapisi.
- On plan, orta plan ve arka plan.
- Hikayenin donemine uygun esyalar.
- Mekana uygun isik ve renk duzeni.

Ayni odanin sadece farkli kamera acilarini kullanarak
3 farkli mekan olusturmus gibi davranma.

Mekanlar hikayenin gercek olaylarini takip etmeli.

==================================================
3. KARAKTER ANIMASYONU
==================================================

Karakterler hareketsiz heykel gibi durmasin.

Hikayeye uygun olarak:
- Yurume.
- Kosma.
- Durma.
- Saga ve sola donme.
- Birbirine bakma.
- El hareketleri.
- Bir nesneyi tutma.
- Bir nesneye uzanma.
- Egilme.
- Sasirma.
- Korkma.
- Sevinme.
- Konusma.

hareketlerini kullan.

Ayni anda her hareketi kullanmak zorunda degilsin.
Hikayede gercekten olan hareketleri sec.

Konusan karakterlerin agiz hareketlerini ses zarfiyle eslestir.

==================================================
4. GERCEK MOTOR API'LERI
==================================================

Asagidaki orijinal API'leri kullan.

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

CamPath anahtarlarinda:
- t
- pos
- look
- fov
- move
- dur

alanlarini kullan.

Kamera hareketlerinde:
- glide: yumusak kamera gecisi.
- whip: hizli sinematik kamera gecisi.
- cut: gerekli oldugunda sert kesme.

Ornek disinda yeni fonksiyon veya sinif uydurma.
Orijinal dosyada bulunmayan importlari kullanma.

==================================================
5. KAMERA
==================================================

Kamera sabit kalmasin.

Hikaye boyunca:
- Genis plan.
- Orta plan.
- Yakin plan.
- Karakter takibi.
- Olay aninda hizli yakinlasma.
- Mekanlar arasinda sinematik gecis.
- Gerektiginde whip hareketi.

kullan.

Kamera hareketlerini hikayenin olaylarina ve kelime zamanlarina bagla.

Mekan degistiginde kamera da yeni mekana gecsin.

==================================================
6. CEVRE ANIMASYONU
==================================================

Hikayeye uygun oldugu durumlarda:
- Hareketli araclar.
- Acilip kapanan kapilar.
- Sallanan bayraklar.
- Akan su.
- Dalgalanan deniz.
- Alev ve duman.
- Yagmur ve kar.
- Ucan kuslar.
- Hareketli insanlar.
- Esyalarin hareket etmesi.

gibi detaylar ekle.

Her sahnede gereksiz efekt kullanma.
Efektler hikayeyi desteklesin.

==================================================
7. ISIK VE GOLGE
==================================================

- Isik kaynagi mumkun oldugunca goruntude bulunsun.
- Sicak ve soguk renkleri birlikte kullan.
- Gercek cast shadow kullan.
- Ortam derinligini koru.
- Orijinal bloom ve post-processing sistemini koru.

==================================================
8. KELIME ZAMANLARI
==================================================

W() icinde yalnizca asagidaki kelimeleri kullan:

{json.dumps(word_names, ensure_ascii=False)}

Kurallar:
- Kelimeleri listedeki yazimlariyla aynen kopyala.
- Turkce karakterleri degistirme.
- Listede olmayan kelime kullanma.
- W('kelime', sira) seklini kullan.
- Her animasyon olayini uygun kelimeye bagla.
- Olmayan kelimeyi tahmin etme.

==================================================
9. TEKNIK ZORUNLULUKLAR
==================================================

- Yeni render motoru yazma.
- Orijinal Three.js sistemini koru.
- Canvas 2D yumurta karakterlerini koru.
- Orijinal import yollarini kullan.
- Orijinal paint.js, toon.js, camera.js, fx.js ve props.js
  sistemlerinden yararlan.
- Ornekte bulunmayan API uydurma.
- setup(ctx) ve frame(t, ctx) yapisini koru.
- Her frame icinde animasyonlari zamana gore guncelle.
- Butun sahneler render edilebilir olmali.
- Eksik kod veya TODO birakma.
- Yer tutucu sahne olusturma.
- Kodun tamamini tek dosyada ver.

==================================================
10. CIKTI
==================================================

NAME degeri:
"{story_dir.name}"

FPS:
30

DUR:
Seslendirmedeki son kelimenin bitis zamanina uygun olsun.

Asagidakiler disari aktarilmali:
- NAME
- FPS
- DUR
- CUES
- setup(ctx)
- frame(t, ctx)

SON KONTROL:
- En az 3 farkli mekan var mi?
- Mekanlar gercekten birbirinden farkli mi?
- Karakterler hareket ediyor mu?
- Kamera hareket ediyor mu?
- Hareketler seslendirmeyle uyumlu mu?
- Orijinal yumurta karakter tasarimi korundu mu?
- Butun W() kelimeleri listede var mi?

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
            raise RuntimeError(
                f"Zorunlu kod bolumu eksik: {item}"
            )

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

    print("SINEMATIK SAHNE KODU OLUSTURULDU")
    print("Hikaye:", story_dir.name)
    print("Kelime kontrolu basarili.")
    print("Dosya:", output)


if __name__ == "__main__":
    generate_scene()
