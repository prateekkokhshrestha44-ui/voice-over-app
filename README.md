# Voice Over: free offline text to speech and voice cloning for Mac and Windows

Turn a script into a voice over on your own computer. This free text to speech (TTS) app reads **English, Hindi and Nepali** in ready-made voices, or in a copy of **your own voice**. There is no API key, no account, no subscription and no word limit to pay for, and it works offline after setup.

![Voice Over app: paste a script, choose a language and voice, and make a voice over](docs/voice-over-app-screenshot.jpg)

## Features

- **Script to voice over:** paste text, get an MP3 or WAV for YouTube videos, Shorts, Reels, lessons, presentations or podcasts.
- **Voice cloning:** record about 20 seconds of yourself and the app reads scripts in your voice.
- **Nepali text to speech:** four Nepali voices, one man and three women. **Hindi text to speech:** four voices. **English:** six voices, British and American.
- **Control:** speed, length of pauses, and longer pauses with `...` or a new line.
- **Private:** your scripts, recordings and voice overs stay on your computer.
- **Simple setup:** one setup file for Mac and one for Windows.

## Install on Mac or Windows

You need about 8 GB of free space (Mac) or 12 GB (Windows). Setup downloads about 5 GB once. After that the app works offline.

First get the files: on the GitHub page, click **Code**, then **Download ZIP**, and unzip it. Put the folder where you want to keep it, because it should not be moved after setup.

### Mac (Apple chip, M1 or newer, macOS 14 or newer)

1. Open the Terminal app. Type `sh ` with a space after it, drag `setup.command` from the folder into the window, and press Return.
2. When it says Voice Over is ready, open the app the same way with `start.command`. After the first time you can try double-clicking it. If macOS blocks it, use Terminal, or allow it in System Settings, Privacy & Security.

### Windows (64-bit Windows 10 or 11, Intel or AMD)

1. Double-click `setup.bat`. If Windows shows a blue warning, click **More info**, then **Run anyway**.
2. When it says Voice Over is ready, double-click `start.bat`.

If setup stops, read its last message and run it again. It keeps what it has already downloaded.

## Use

The app opens in your browser at http://localhost:8765. Keep the black or white window open while you use it, and close it to stop.

1. Paste a script and choose a language, voice, speed and pauses. Write Hindi and Nepali in Devanagari letters.
2. Click "Make voice over". Play it, then click Save MP3 or Save WAV if you want to keep it. Saved files go to your Downloads folder and stay in `outputs/`.

A voice over you did not save disappears when the next one is ready.

A new line, or `...`, makes a longer pause.

### Clone your own voice

Choose "My voice" and record yourself for about 20 seconds in a quiet room, or choose an audio file. **Only use your own voice, or a voice whose owner has agreed.**

- The app copies how you sound, not the words, so read any text you like. The first 10 seconds matter most, so start at the pace you want.
- It is slower than the ready-made voices, most of all the first time after starting. On Windows it is very slow: a test PC took 2 to 3 minutes for one or two short sentences. It does not use the graphics card there.
- Write numbers as words. Nepali is read through the model's Hindi mode, because it has no Nepali mode.
- Your recording stays in `my-voice/` on your computer. A new recording deletes the old one.

## Remove

Delete this folder. The "My voice" model is in `.cache/huggingface/hub` in your user folder; delete the `chatterbox` and `S3Tokenizer` folders there.

## Questions

**Is it really free?** Yes. It runs open voice models on your computer, so there is nothing to pay for per word or per month.

**Does it need the internet?** Only for setup. After that it works offline.

**Can I use it for Nepali or Hindi videos?** Yes. Write the script in Devanagari letters and choose the language.

**Does it work on Intel Macs, Linux or phones?** No. It needs an Apple-chip Mac or a 64-bit Windows PC.

## What it uses

| Part | For | License |
| --- | --- | --- |
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) | English and Hindi voices | Apache 2.0 |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) | Runs the Nepali voices | GPL 3.0 |
| [Piper voices](https://huggingface.co/rhasspy/piper-voices) | Nepali voice 1 (trained on CC0 recordings), voices 2 to 4 (trained on [CC BY-SA 4.0 recordings](https://www.openslr.org/43/)) | See each voice's card |
| [Chatterbox](https://github.com/resemble-ai/chatterbox) | "My voice" | MIT |

## License

The code in this repository is under the [MIT license](LICENSE). The voices and the software that setup downloads are not part of it and keep their own licenses, listed above. Nepali voices 2 to 4 need credit: "Google Nepali TTS data (CC BY-SA 4.0) and Hi-Fi TTS (CC BY 4.0)".

## For developers

`python test_engine.py` and `python test_server.py` run the quick tests and `python smoke_test.py --own` makes audio with every kind of voice, both with the Python in `.venv`. The "Setup test" workflow installs the app from scratch on a clean Mac and a clean Windows PC.
