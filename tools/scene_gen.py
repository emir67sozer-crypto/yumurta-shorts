
name: Test Daily Story

on:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  generate-story:
    runs-on: ubuntu-latest

    steps:
      - name: Depoyu indir
        uses: actions/checkout@v4

      - name: Node.js kur
        uses: actions/setup-node@v4
        with:
          node-version: 20

      - name: Python kur
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Chrome kur
        uses: browser-actions/setup-chrome@v1

      - name: FFmpeg kur
        run: |
          sudo apt-get update
          sudo apt-get install -y ffmpeg

      - name: Python kutuphanelerini kur
        run: |
          pip install -r requirements.txt
          pip install "google-genai>=2.25.0"

      - name: Gemini ile hikaye olustur
        run: python tools/daily_story.py
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          GEMINI_MODEL: gemini-3.5-flash-lite

      - name: Gemini ile ses olustur
        run: python tools/voice_gen.py
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}

      - name: Kelime zamanlari ve dudak senkronu
        run: |
          STORY_DIR=$(find stories -mindepth 3 -maxdepth 3 -type f -name voice.wav ! -path 'stories/is-odasi/*' -printf '%h\n' | sed 's#/voice$##' | sort | tail -n 1)
          test -n "$STORY_DIR"

          python tools/kelime_saat.py \
            "$STORY_DIR/voice/voice.wav" \
            "$STORY_DIR/voice/script.txt" \
            "$STORY_DIR/voice/words.json"

          python tools/zarf.py \
            "$STORY_DIR/voice/voice.wav" \
            "$STORY_DIR/voice/env.json"

      - name: Gemini ile sahne kodu olustur
        run: python tools/scene_gen.py
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          GEMINI_MODEL: gemini-3.5-flash-lite

      - name: Orijinal render motorunu kur
        working-directory: engine
        run: npm install

      - name: Hikayenin ses ve sahne zamanlarini hazirla
        env:
          CHROME_PATH: /usr/bin/google-chrome
        run: |
          STORY_DIR=$(find stories -mindepth 3 -maxdepth 3 -type f -name voice.wav ! -path 'stories/is-odasi/*' -printf '%h\n' | sed 's#/voice$##' | sort | tail -n 1)
          STORY_NAME=$(basename "$STORY_DIR")

          cd engine
          node render.mjs "$STORY_NAME" --cues

      - name: Muzik ve efektleri seslendirmeye miksle
        run: |
          STORY_DIR=$(find stories -mindepth 3 -maxdepth 3 -type f -name voice.wav ! -path 'stories/is-odasi/*' -printf '%h\n' | sed 's#/voice$##' | sort | tail -n 1)

          python engine/audio/mix.py "$STORY_DIR"

      - name: Tam cozunurlukte MP4 videosu olustur
        env:
          CHROME_PATH: /usr/bin/google-chrome
        run: |
          STORY_DIR=$(find stories -mindepth 3 -maxdepth 3 -type f -name voice.wav ! -path 'stories/is-odasi/*' -printf '%h\n' | sed 's#/voice$##' | sort | tail -n 1)
          STORY_NAME=$(basename "$STORY_DIR")

          cd engine
          node render.mjs "$STORY_NAME"

      - name: MP4 dosyasini kontrol et
        run: |
          STORY_DIR=$(find stories -mindepth 3 -maxdepth 3 -type f -name voice.wav ! -path 'stories/is-odasi/*' -printf '%h\n' | sed 's#/voice$##' | sort | tail -n 1)

          echo "Olusturulan dosyalar:"
          ls -lh "$STORY_DIR/out"

          test -n "$(find "$STORY_DIR/out" -maxdepth 1 -type f -name '*.mp4' -print -quit)"

      - name: Hikaye ve MP4 videosunu kaydet
        uses: actions/upload-artifact@v4
        with:
          name: gunun-hikayesi
          path: |
            stories/*/SCRIPT.md
            stories/*/draft.json
            stories/*/story.js
            stories/*/voice/*
            stories/*/audio/*
            stories/*/out/*.mp4
          if-no-files-found: error
