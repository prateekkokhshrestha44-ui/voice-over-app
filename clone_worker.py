"""Speaks in the voice of a recording, using Chatterbox (runs in .venv). One JSON request per line in, one JSON reply per line out."""
import json, os, sys
os.environ.setdefault('HF_HUB_OFFLINE', '1')        # the model is already on this Mac; never go online
out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1)      # library messages go to stderr so replies stay clean
import numpy as np, soundfile as sf, mlx.core as mx
from mlx_audio.tts.utils import load_model
model, conds, ref = load_model('mlx-community/chatterbox-fp16'), None, None
for line in sys.stdin:
    try:
        r = json.loads(line)
        key = (r['ref'], os.path.getmtime(r['ref']))
        if key != ref:
            a, sr = sf.read(r['ref'], dtype='float32')
            loud = np.where(np.abs(a) > np.abs(a).max() * .05)[0]   # start at the first word: only the opening seconds are studied
            a = a[max(0, loud[0] - sr // 20):]
            conds, ref = model.prepare_conditionals(mx.array(a), sr, 0.5), key
        # Hindi mode reads Devanagari; the model has no Nepali mode of its own
        g = next(iter(model.generate(r['text'], conds=conds, exaggeration=0.5, cfg_weight=r.get('cfg', 0.5), temperature=r.get('temp', 0.6), lang_code={'ne': 'hi'}.get(r['lang'], r['lang']), verbose=False)))
        sf.write(r['out'], np.array(g.audio, dtype=np.float32), g.sample_rate)
        reply = {'ok': True}
    except Exception as e:
        reply = {'ok': False, 'error': repr(e)}
    out.write(json.dumps(reply) + '\n'); out.flush()
