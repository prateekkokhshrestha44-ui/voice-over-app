"""Real Nepali voices, using Piper (runs in .venv). One JSON request per line in, one JSON reply per line out."""
import json, os, sys
out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1)
import numpy as np, soundfile as sf
from piper_tts import PiperVoice, SynthesisConfig
HERE, loaded = os.path.dirname(os.path.abspath(__file__)), {}
for line in sys.stdin:
    try:
        r = json.loads(line)
        _, name, speaker = r['voice'].split('-')            # e.g. ne-google-8
        if name not in loaded: loaded[name] = PiperVoice.load(os.path.join(HERE, 'piper-voices', f'ne_NP-{name}-medium.onnx'))
        v = loaded[name]
        cfg = SynthesisConfig(speaker_id=int(speaker) if v.config.num_speakers > 1 else None, length_scale=1 / r['speed'])
        a = np.concatenate([p for c in v.synthesize(r['text'], cfg) for p in (c.audio_float_array, np.zeros(int(.18 * c.sample_rate), np.float32))])
        sf.write(r['out'], a, v.config.sample_rate)
        reply = {'ok': True}
    except Exception as e:
        reply = {'ok': False, 'error': repr(e)}
    out.write(json.dumps(reply) + '\n'); out.flush()
