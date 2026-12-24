"""Turns a script into speech on this computer: Kokoro and Piper for ready-made voices; for your own, Swar (Nepali), VoxCPM2 (Mac) and Chatterbox (Windows). Nothing is sent online."""
import json, os, re, shutil, subprocess, tempfile, threading, uuid
import numpy as np, soundfile as sf

LIB = os.environ.get('LIB', os.path.expanduser('~/lemo-opuscar'))
HERE = os.path.dirname(os.path.abspath(__file__))
MY_VOICES = os.path.join(HERE, 'my-voice')            # <language>/recording.wav is the latest one; saved ones are <language>/<id>.wav, each with its name in <id>.json
WINDOWS = os.name == 'nt'
def _python(env): return os.path.join(HERE, env, *(('Scripts', 'python.exe') if WINDOWS else ('bin', 'python')))
MAIN_PYTHON = _python('.venv')
CLONE_PYTHON = _python('.venv-voice')                                 # Windows only
SWAR_PYTHON, SWAR_MODEL = _python('.venv-swar'), os.path.join(HERE, 'models', 'swar', 'swar.pt')      # Nepali in your own voice
VOX_MODEL = os.path.join(HERE, 'models', 'voxcpm2', 'model.safetensors')      # English and Hindi in your own voice, Mac only
KOKORO = os.path.join(HERE, 'models')                                  # setup puts the files here; else use Lemo-Opuscar's copy
if not os.path.isfile(os.path.join(KOKORO, 'kokoro-v1.0.onnx')): KOKORO = os.path.join(LIB, 'core', 'tts')
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = shutil.which('ffmpeg') or 'ffmpeg'
LANGS = {'en': 'English', 'hi': 'Hindi', 'ne': 'Nepali'}
_EN = [
    ('bm_george', 'George', 'British man, calm'),
    ('am_michael', 'Michael', 'American man, warm'),
    ('bm_lewis', 'Lewis', 'British man, deep'),
    ('am_fenrir', 'Fenrir', 'American man, lively'),
    ('af_heart', 'Heart', 'American woman, warm'),
    ('bf_emma', 'Emma', 'British woman, clear'),
]
_HI = [('hm_omega', 'Omega', 'man'), ('hm_psi', 'Psi', 'man'), ('hf_alpha', 'Alpha', 'woman'), ('hf_beta', 'Beta', 'woman')]
_NE = [
    ('ne-chitwan-0', 'Nepali voice 1', 'man'),
    ('ne-google-8', 'Nepali voice 2', 'woman, lower'),
    ('ne-google-14', 'Nepali voice 3', 'woman'),
    ('ne-google-3', 'Nepali voice 4', 'woman, higher'),
]
VOICES = {'en': _EN, 'hi': _HI, 'ne': _NE}
PARAGRAPH_PAUSE, SENTENCE_PAUSE, PART_PAUSE = 0.6, 0.18, 0.12
MY_PARAGRAPH, MY_SENTENCE, MY_ELLIPSIS = 0.65, 0.4, 0.65      # own voice: the model rushes from one sentence to the next, so the app sets the pauses
_model, _lock = None, threading.Lock()


def split_script(text, limit=300):
    """[(chunk, pause_after_seconds)]. Paragraphs split at blank lines or new lines; long ones at sentence ends."""
    out = []
    for para in (re.sub(r'\s+', ' ', p).strip() for p in text.splitlines()):
        if not re.search(r'\w', para):
            continue
        pieces = []
        for s in re.split(r'(?<=[.!?…।॥])["\')\]”’]*\s+', para):
            while len(s) > limit:                      # one very long sentence: cut at a comma, else a space
                cut = max(s.rfind(', ', 0, limit) + 1, 0) or s.rfind(' ', 0, limit)
                cut = cut if cut > 0 else limit
                pieces.append(s[:cut].strip()); s = s[cut:].strip()
            if s:
                pieces.append(s)
        chunks = []
        for s in pieces:                               # keep neighbours together: short sentences alone sound sing-song
            if chunks and len(chunks[-1]) + len(s) + 1 <= limit:
                chunks[-1] += ' ' + s
            else:
                chunks.append(s)
        out += [(c, SENTENCE_PAUSE) for c in chunks[:-1]] + [(chunks[-1], PARAGRAPH_PAUSE)]
    return out


def split_own(text, limit=200):
    """Like split_script, but one sentence per part, so each full stop gets a real pause. "..." makes a longer one."""
    out = []
    for para in text.splitlines():
        parts = []
        for bit in re.split(r'(?:\.{3,}|…)\s*', para):
            sentences = [s for s in re.split(r'(?<=[.!?।॥])["\')\]”’]*\s+', re.sub(r'\s+', ' ', bit).strip()) if re.search(r'\w', s)]
            for s in sentences:
                pieces = split_script(s, limit)
                parts += [[c, PART_PAUSE] for c, _ in pieces[:-1]] + [[pieces[-1][0], MY_SENTENCE]]
            if sentences:                              # "..." follows (the end of the line is set below)
                parts[-1][1] = MY_ELLIPSIS
                if parts[-1][0][-1].isalnum(): parts[-1][0] += ','      # keep the voice up: the thought goes on
        if parts:
            parts[-1][1] = MY_PARAGRAPH
            if parts[-1][0][-1] == ',': parts[-1][0] = parts[-1][0][:-1]
            out += [tuple(p) for p in parts]
    return out


def recording(voice, lang):
    """The recording to copy: 'me' is the latest one, 'me-<id>' a saved one. None if there is none."""
    if voice != 'me':
        p = os.path.join(MY_VOICES, lang, voice[3:] + '.wav')
        return p if re.fullmatch(r'me-[0-9a-f]{8}', voice) and os.path.isfile(p) else None
    # no recording in this language yet: borrow another one, except for Nepali, which needs Nepali speech
    places = [lang] + ([''] if lang == 'ne' else ['', *(l for l in LANGS if l != lang)])     # '' is where older versions kept the only recording
    return next((p for l in places if os.path.isfile(p := os.path.join(MY_VOICES, l, 'recording.wav'))), None)


def saved_voices(lang):
    d = os.path.join(MY_VOICES, lang); out = []
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if f.endswith('.json') and recording(v := 'me-' + f[:-5], lang):
            with open(os.path.join(d, f), encoding='utf-8') as h: out.append({'id': v, 'name': json.load(h)['name']})
    return sorted(out, key=lambda v: v['name'].lower())


def save_voice(lang, name):
    """Keeps the latest recording under a name, so a new recording does not replace it. Returns (id, problem)."""
    name = re.sub(r'\s+', ' ', name).strip()[:40]
    if not name: return None, 'Please type a name for this voice.'
    if any(v['name'].lower() == name.lower() for v in saved_voices(lang)): return None, 'You already have a saved voice with this name. Please choose another name.'
    d, new = os.path.join(MY_VOICES, lang), uuid.uuid4().hex[:8]
    with _lock:
        if not os.path.isfile(os.path.join(d, 'recording.wav')): return None, f'Please record your voice in {LANGS[lang]} first.'
        for x in ('.wav', '.txt'):
            if os.path.isfile(os.path.join(d, 'recording' + x)): shutil.copyfile(os.path.join(d, 'recording' + x), os.path.join(d, new + x))
        with open(os.path.join(d, new + '.json'), 'w', encoding='utf-8') as f: json.dump({'name': name}, f, ensure_ascii=False)
    return 'me-' + new, None


def delete_voice(lang, voice):
    p = recording(voice, lang) if voice != 'me' else None
    if not p: return False
    with _lock:
        for x in ('.json', '.txt', '.wav'):
            if os.path.isfile(p[:-4] + x): os.unlink(p[:-4] + x)
    return True


def own_ready(lang):
    need = (SWAR_PYTHON, SWAR_MODEL) if lang == 'ne' else (CLONE_PYTHON,) if WINDOWS else (MAIN_PYTHON, VOX_MODEL)
    return all(os.path.isfile(p) for p in need)


def is_mine(voice): return voice == 'me' or voice.startswith('me-')


def check(text, voice, speed, lang='en', pauses=1.0):
    """Returns a plain-language problem, or None."""
    if not re.search(r'\w', text): return 'Please paste a script first.'
    if lang not in LANGS: return 'Please choose a language from the list.'
    deva = bool(re.search(r'[\u0900-\u097F]', text))
    if lang == 'en' and deva: return 'This script has Hindi or Nepali text. Please change the language above.'
    if lang != 'en' and not deva: return f'Please write the {LANGS[lang]} script in Devanagari letters, or change the language to English.'
    if len(text) > 50000: return 'This script is very long. Please split it into parts of under 50,000 characters.'
    if is_mine(voice):
        if not own_ready(lang): return '"My voice" is not installed for this language. Please run the setup file again.'
        if not recording(voice, lang): return 'Please record your voice in Nepali first.' if voice == 'me' and lang == 'ne' else 'Please record your voice first.' if voice == 'me' else 'This saved voice is no longer there. Please choose another one.'
    elif voice not in {v[0] for v in VOICES[lang]}: return 'Please choose a voice from the list.'
    if not 0.5 <= pauses <= 2: return 'Pauses must be between 0.5 and 2.'
    if not 0.7 <= speed <= 1.3: return 'Speed must be between 0.7 and 1.3.'


def model():
    global _model
    if _model is None:
        import espeakng_loader
        from kokoro_onnx import Kokoro
        short = os.path.realpath(os.path.expanduser('~/.cache/lemo-opuscar/espeak-ng-data'))
        if os.path.isdir(short): espeakng_loader.get_data_path = lambda: short
        _model = Kokoro(os.path.join(KOKORO, 'kokoro-v1.0.onnx'), os.path.join(KOKORO, 'voices-v1.0.bin'))
    return _model


def trim(a, sr):
    nz = np.where(np.abs(a) > np.abs(a).max() * .02)[0]
    return a[max(0, nz[0] - int(.03 * sr)): nz[-1] + int(.08 * sr)] if len(nz) else a


class Problem(Exception):
    """Something the person can fix; the page shows the message as it is."""


class Worker:
    """Keeps a model that needs the app's own .venv running between parts, and closes it after 10 idle minutes to free memory."""
    def __init__(self, python, script): self.python, self.script, self.proc, self.timer = python, script, None, None

    def speak(self, **request):
        if self.timer: self.timer.cancel()
        if self.proc is None or self.proc.poll() is not None:
            self.proc = subprocess.Popen([self.python, os.path.join(HERE, self.script)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        fd, tmp = tempfile.mkstemp(suffix='.wav'); os.close(fd)
        try:
            self.proc.stdin.write(json.dumps({**request, 'out': tmp}) + '\n'); self.proc.stdin.flush()
            reply = json.loads(self.proc.stdout.readline() or '{"ok": false, "error": "the voice model stopped"}')
            if reply.get('problem'): raise Problem(reply['problem'])
            if not reply['ok']: raise RuntimeError(reply['error'])
            return sf.read(tmp, dtype='float32')
        finally:
            os.unlink(tmp)
            self.timer = threading.Timer(600, self.close); self.timer.daemon = True; self.timer.start()

    def close(self):
        with _lock:
            if self.proc: self.proc.stdin.close(); self.proc.wait(); self.proc = None


clone, piper, swar = Worker(CLONE_PYTHON, 'clone_worker.py'), Worker(MAIN_PYTHON, 'piper_worker.py'), Worker(SWAR_PYTHON, 'swar_worker.py')
vox = Worker(MAIN_PYTHON, 'vox_worker.py')


def save_recording(data, lang, script=''):
    """Stores a browser recording or an audio file as the voice to copy in this language. The old one is deleted, but only once the new one is good. `script` is the text that was read, if known.
    Returns a problem, or None."""
    d = os.path.join(MY_VOICES, lang); os.makedirs(d, exist_ok=True)
    mine, new = os.path.join(d, 'recording.wav'), os.path.join(d, 'recording.new.wav')
    # -t 30: the model learns from the first seconds only; loudnorm evens out quiet microphones
    p = subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', 'pipe:0', '-vn', '-t', '30', '-ac', '1', '-af', 'highpass=f=70,loudnorm=I=-20', '-ar', '24000', new], input=data)
    if p.returncode:
        if os.path.exists(new): os.unlink(new)
        return 'This recording could not be read. Please try again.'
    a, sr = sf.read(new)
    problem = None
    if len(a) < 8 * sr: problem = 'That was too short. Please read for at least 10 seconds.'
    elif np.abs(a).max() < .02: problem = 'The recording is silent. Please check the microphone.'
    if problem: os.unlink(new); return problem
    a = trim(a, sr)                                     # start at the first word: the model only studies the opening seconds
    sf.write(new, a, sr)
    with _lock:                                         # the new recording takes the old one's place; only voices saved by name stay
        os.replace(new, mine)
        if os.path.exists(mine[:-4] + '.txt'): os.unlink(mine[:-4] + '.txt')
        if script.strip():
            with open(mine[:-4] + '.txt', 'w', encoding='utf-8') as f: f.write(script)


def trim_own(a, sr):
    """Own-voice parts end in breath and room noise that would add to the pause: cut to the speech itself."""
    h = sr // 100; rms = np.array([np.sqrt((a[i:i + h] ** 2).mean()) for i in range(0, len(a) - h, h)])
    loud = np.where(rms > rms.max() * .05)[0] if len(rms) else []
    return a[max(0, loud[0] * h - int(.03 * sr)): (loud[-1] + 1) * h + int(.06 * sr)] if len(loud) else a


def level(a):
    """Own-voice parts come out at uneven loudness: bring each to the same level, with soft edges."""
    loud = a[np.abs(a) > np.abs(a).max() * .05]
    a = a * (0.1 / max(float(np.sqrt((loud ** 2).mean())), 1e-4)) if len(loud) else a.copy()
    n = min(240, len(a) // 2); r = np.linspace(0, 1, n, dtype=np.float32)
    a[:n] *= r; a[len(a) - n:] *= r[::-1]
    return a


def words_read(ref):
    """The text that was read in a recording, if the app knows it."""
    if not os.path.isfile(ref[:-4] + '.txt'): return ''
    with open(ref[:-4] + '.txt', encoding='utf-8') as f: return f.read()


def make(text, voice, speed, base, lang='en', pauses=1.0, progress=lambda done, total: None):
    """Writes base.wav and base.mp3; returns the length in seconds."""
    mine = is_mine(voice)
    ref = recording(voice, lang) if mine else None
    stretch = mine or voice.startswith('ne-')           # these have no reliable speed control: stretch at the end, same pitch
    chunks, audio, sr = split_own(text) if mine else split_script(text), [], 24000
    with _lock:
        progress(0, len(chunks))
        for i, (chunk, pause) in enumerate(chunks):
            if mine and lang == 'ne': a, sr = swar.speak(text=chunk, ref=ref, script=words_read(ref))
            elif mine and not WINDOWS: a, sr = vox.speak(text=chunk, lang=lang, ref=ref)
            elif mine: a, sr = clone.speak(text=chunk, lang=lang, ref=ref)
            elif voice.startswith('ne-'): a, sr = piper.speak(text=chunk, voice=voice)
            else: a, sr = model().create(chunk, voice=voice, speed=speed, lang=lang if lang != 'en' else 'en-gb' if voice[0] == 'b' else 'en-us')
            audio.append(level(trim_own(a, sr)) if mine else trim(a, sr))
            # own voice is stretched afterwards, so allow for that here and the pause stays as chosen
            if i < len(chunks) - 1: audio.append(np.zeros(int(pause * pauses * (speed if stretch else 1) * sr), dtype=np.float32))
            progress(i + 1, len(chunks))
    full = np.concatenate(audio)
    peak = np.abs(full).max()
    if peak > 0: full = full * (0.89 / peak)
    sf.write(base + '.wav', full, sr)
    if stretch and speed != 1:
        subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', base + '.wav', '-af', f'atempo={speed}', base + '.tmp.wav'], check=True)
        os.replace(base + '.tmp.wav', base + '.wav')
    subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', base + '.wav', '-b:a', '192k', base + '.mp3'], check=True)
    return sf.info(base + '.wav').duration
