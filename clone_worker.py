"""Speaks English and Hindi in the voice of a recording, using Chatterbox (Windows, runs in .venv-voice). One JSON request per line in, one JSON reply per line out.
"clone_worker.py --download" fetches the model (about 3.1 GB) and checks that it loads."""
import json, os, sys
DOWNLOAD = '--download' in sys.argv
if not DOWNLOAD: os.environ['HF_HUB_OFFLINE'] = '1'  # the model is already on this computer; never go online
out = os.fdopen(os.dup(1), 'w'); os.dup2(2, 1)      # library messages go to stderr so replies stay clean
import numpy as np, soundfile as sf
SETTINGS = dict(exaggeration=0.5, cfg_weight=0.5, temperature=0.6)

import librosa, tempfile, torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
model = ChatterboxMultilingualTTS.from_pretrained(device='cuda' if torch.cuda.is_available() else 'cpu')
def listen(a, sr):
    with tempfile.TemporaryDirectory() as d:
        sf.write(os.path.join(d, 'ref.wav'), a, sr)
        model.prepare_conditionals(os.path.join(d, 'ref.wav'), exaggeration=0.5)
def speak(text, lang):
    return model.generate(text, language_id=lang, **SETTINGS).squeeze(0).numpy().astype(np.float32), model.sr

if DOWNLOAD: sys.exit()
ref = None
for line in sys.stdin:
    try:
        r = json.loads(line)
        key = (r['ref'], os.path.getmtime(r['ref']))
        if key != ref:
            a, sr = sf.read(r['ref'], dtype='float32')
            loud = np.where(np.abs(a) > np.abs(a).max() * .05)[0]   # start at the first word: only the opening seconds are studied
            listen(a[max(0, loud[0] - sr // 20):], sr); ref = key
        a, sr = speak(r['text'], r['lang'])
        sf.write(r['out'], a, sr)
        reply = {'ok': True}
    except Exception as e:
        reply = {'ok': False, 'error': repr(e)}
    out.write(json.dumps(reply) + '\n'); out.flush()
