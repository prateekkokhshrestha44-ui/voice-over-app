# Voice Over

Paste a script, get an audio file. Runs on this Mac, free, no API, no internet needed.

1. Double-click `start.command` in Finder. The app opens in your browser at http://localhost:8765.
2. Paste a script, choose a voice and speed, and click "Make voice over".
3. Play it, or save it as MP3 or WAV. Every file is also kept in `outputs/`.

Keep the Terminal window open while using the app. Close it to stop.
A new line in the script makes a longer pause.

Languages: English, Hindi and Nepali. Write Hindi and Nepali scripts in Devanagari letters.

## Your own voice

Choose "My voice", then record yourself for about 20 seconds in a quiet room (or choose an audio file). Only use your own voice.
The app copies how you sound, not the words, so read any text you like. Only the first 10 seconds shape the sound and rhythm most, so start at the pace you want.
Pauses: each full stop gets a short pause, `...` and a new line get a longer one. The Pauses slider changes them all.
It is slower than the ready-made voices, most of all the first time after starting. Write numbers as words.
The model has no Nepali mode, so Nepali is read through its Hindi mode.
Your recording stays in `my-voice/`. A new recording deletes the old one. Delete that folder to remove it.

## What it uses (all free, all on this Mac)

- Kokoro (Apache 2.0): English and Hindi voices, from the copy in `~/lemo-opuscar`; do not delete that folder.
- Piper (GPL 3.0): Nepali voices in `piper-voices/`. Voice 1 was trained on CC0 recordings, voices 2 to 4 on CC BY-SA 4.0 recordings (openslr.org/43).
- Chatterbox (MIT, converted by mlx-community): your own voice, in `~/.cache/huggingface`.

Tests: `~/lemo-opuscar/.venv/bin/python test_engine.py`

## Setting it up on another Mac

This repository holds only the code. The models, your recording and your voice overs are not in it.

1. `brew install ffmpeg python`
2. In this folder: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. Chatterbox: `.venv/bin/hf download mlx-community/chatterbox-fp16` and `.venv/bin/hf download mlx-community/S3TokenizerV2`
4. Nepali voices: put `ne_NP-google-medium` and `ne_NP-chitwan-medium` (`.onnx` and `.onnx.json`) from huggingface.co/rhasspy/piper-voices in `piper-voices/`.
5. Kokoro: needs a Python environment at `$LIB/.venv` with `kokoro-onnx==0.6.1` and `soundfile`, and `kokoro-v1.0.onnx` and `voices-v1.0.bin` in `$LIB/core/tts` (`LIB` is `~/lemo-opuscar` unless set).
