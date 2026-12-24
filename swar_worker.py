"""Speaks Nepali in the voice of a recording, using Swar (runs in .venv-swar). One JSON request per line in, one JSON reply per line out."""
import json, os, re, sys, tempfile
os.environ.update(HF_HUB_OFFLINE='1', PYTORCH_ENABLE_MPS_FALLBACK='1')      # never go online
out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1)      # library messages go to stderr so replies stay clean
HERE = os.path.dirname(os.path.abspath(__file__)); MODEL = os.path.join(HERE, 'models', 'swar')
sys.path[:0] = [os.path.join(HERE, 'swar')]
import librosa, numpy as np, soundfile as sf, torch, torchaudio
_load = torch.load
torch.load = lambda *a, **k: _load(*a, **{**k, 'weights_only': True})       # the model file may only hold numbers, never code
def _read(path, *a, **k):
    x, sr = sf.read(path, dtype='float32', always_2d=True)
    return torch.from_numpy(x.T.copy()), sr
torchaudio.load = _read                             # the built-in one needs an extra package
from clone import _speech_islands, patch_f5_chunker, set_pace, speed_for, to_model_text
from eval_heldout import ed
from frontend import normalize
from kriti_onnx import KritiONNX
from pron_cer import fold
SR, SURE, CLEAR = 24000, 0.8, 0.2                   # SURE: below this the recording is not clear Nepali. CLEAR: above this, try the sentence again
f5 = None
ears = KritiONNX(os.path.join(MODEL, 'kriti'), providers=['CPUExecutionProvider'])


def wrong(want, heard):
    w = fold(re.sub(r'[^\w\s\u0900-\u0963]', '', want))
    return ed(w, fold(heard)) / max(1, len(w))


def exact_words(heard, script):
    """The part of the script that was read in this piece. Swar needs exact words, and the recogniser makes small mistakes."""
    words, n = script.split(), len(heard.split())
    spans = [' '.join(words[i:i + k]) for k in range(max(1, n - 3), n + 4) for i in range(len(words) - k + 1)]
    best = min(spans, key=lambda s: wrong(s, heard), default='')
    return best if best and wrong(best, heard) < .25 else heard         # said something else: trust the recogniser


def pieces(path):
    """The recording cut at its pauses into pieces of up to 10 seconds."""
    w, _ = librosa.load(path, sr=SR); w = w / max(1e-4, np.abs(w).max()) * .9
    segs = []
    for a, b in _speech_islands(w, SR, top_db=30, bridge=.25):
        if segs and (b - segs[-1][0]) / SR <= 10: segs[-1][1] = b
        else: segs.append([a, b])
    return [w[max(0, a - 2880):b + 2880][:12 * SR] for a, b in segs]     # Swar cannot use more than 12 seconds


def listen(path, script, folder):
    """Picks the clearest piece of the recording and its words: Swar copies the voice, pace and tone of that piece."""
    best = None
    for i, a in enumerate(pieces(path)):
        if len(a) < 4 * SR: continue
        p = os.path.join(folder, f'piece{i}.wav'); sf.write(p, a, SR)
        text, sure = ears.read_conf([p])[0]
        if len(text) > 8 and (best is None or sure > best[2]): best = (p, text, sure)
    if best is None or best[2] < SURE: return None
    print('voice piece:', os.path.basename(best[0]), 'sure', round(best[2], 3), file=sys.stderr)
    return best[0], exact_words(best[1], script) if script else best[1]


def speak(text, voice, path):
    global f5
    if f5 is None:
        from f5_tts.api import F5TTS
        patch_f5_chunker()
        f5 = F5TTS(model='F5TTS_Base', ckpt_file=os.path.join(MODEL, 'swar.pt'), vocab_file=os.path.join(MODEL, 'vocab.txt'),
                   vocoder_local_path=os.path.join(MODEL, 'vocos'), device='mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu')
        f5.ema_model.float()                        # this model breaks in half precision
    set_pace(voice[1], voice[0])
    said, best = to_model_text(text, 'chars'), None
    for seed in (0, 1):                             # a second try only when the recogniser could not follow the first
        a, sr, _ = f5.infer(ref_file=voice[0], ref_text=voice[1], gen_text=said, nfe_step=16, seed=seed, cfg_strength=2.0, speed=speed_for(said), show_info=lambda *a: None)
        sf.write(path, a, sr)
        bad = wrong(normalize(text), ears.read([path])[0])
        if best is None or bad < best[0]: best = (bad, a, sr)
        if bad <= CLEAR: break
    print('misheard', round(best[0], 3), file=sys.stderr)
    sf.write(path, best[1], best[2])


if __name__ == '__main__':
    voice, key = None, None
    with tempfile.TemporaryDirectory() as folder:
        for line in sys.stdin:
            try:
                r = json.loads(line)
                now = (r['ref'], os.path.getmtime(r['ref']))
                if now != key: voice, key = listen(r['ref'], r['script'], folder), now
                if voice is None:
                    reply = {'ok': False, 'problem': 'Your recording does not sound like clear Nepali. Please record yourself reading the Nepali text in a quiet room, then try again.'}
                else:
                    speak(r['text'], voice, r['out']); reply = {'ok': True}
            except Exception as e:
                reply = {'ok': False, 'error': repr(e)}
            out.write(json.dumps(reply) + '\n'); out.flush()
