"""Speaks English and Hindi in the voice of a recording, using VoxCPM2 (Apple-chip Macs, runs in .venv). One JSON request per line in, one JSON reply per line out."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ['HF_HUB_OFFLINE'] = '1'                  # the model is already on this computer; never go online
out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1)      # library messages go to stderr so replies stay clean
import tempfile
import mlx.core as mx, numpy as np, soundfile as sf
from mlx_audio.tts.utils import load_model
model, key = load_model(os.path.join(HERE, 'models', 'voxcpm2')), None
with tempfile.TemporaryDirectory() as folder:
    ref = os.path.join(folder, 'ref.wav')
    for line in sys.stdin:
        try:
            r = json.loads(line)
            now = (r['ref'], os.path.getmtime(r['ref']))
            if now != key:                          # 15 seconds from the first word on are enough to learn the voice
                a, sr = sf.read(r['ref'], dtype='float32'); first = np.where(np.abs(a) > np.abs(a).max() * .05)[0][0]
                sf.write(ref, a[max(0, first - sr // 20):][:15 * sr], sr); key = now
            words, best = len(r['text'].split()), None
            for seed in (2, 1, 3) if r['lang'] == 'hi' else (1, 2, 3):                  # rarely it rambles on or stops early: the length gives that away, so try again
                mx.random.seed(seed)
                g = next(iter(model.generate(text=r['text'], ref_audio=ref)))
                a = np.array(g.audio, dtype=np.float32).reshape(-1); secs = len(a) / g.sample_rate
                off = max(0, secs - words * .9 - 3, words * .15 - secs)
                if best is None or off < best[0]: best = (off, a, g.sample_rate)
                if not off: break
            sf.write(r['out'], best[1], best[2])
            reply = {'ok': True}
        except Exception as e:
            reply = {'ok': False, 'error': repr(e)}
        out.write(json.dumps(reply) + '\n'); out.flush()
