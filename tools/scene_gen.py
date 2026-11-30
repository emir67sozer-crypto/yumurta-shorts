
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

    # JSON kelime listesinin farkli yapilarini destekle.
    if isinstance(words, dict):
        if isinstance(words.get("words"), list):
            word_items = words["words"]
        else:
            word_items = list(words.values())
    elif isinstance(words, list):
        word_items = words
    else:
        raise RuntimeError(
            "words.json icindeki kelime listesi taninamadi!"
        )

    available = set()

    for item in word_items:
        if isinstance(item, dict):
            word = item.get("word", "")
        elif isinstance(item, str):
            word = item
        else:
            continue

        normalized = normalize_word(str(word))

        if normalized:
            available.add(normalized)

    used_words = re.findall(
        r"\bW\(\s*(['\"])([^'\"\n]*)\1",
        code
    )

    invalid = []

    for _, word in used_words:
        if normalize_word(word) not in available:
            invalid.append(word)

    if invalid:
        raise RuntimeError(
            "Gecersiz W kelimeleri: "
            + ", ".join(invalid[:20])
        )
