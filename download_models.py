"""Fetches the ready-made voices (about 500 MB) and checks each file. Safe to run again: finished files are kept."""
import hashlib, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
K = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
P = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/ne/ne_NP/'
FILES = [
    ('models/kokoro-v1.0.onnx', K, '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),
    ('models/voices-v1.0.bin', K, 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'),
    ('piper-voices/ne_NP-chitwan-medium.onnx', P + 'chitwan/medium/', '093c497b0cbe9385bb3af2f2cf3fbc400fe1e07803b2ab43e369c49991ba7e82'),
    ('piper-voices/ne_NP-chitwan-medium.onnx.json', P + 'chitwan/medium/', '809d4d4b8656e85d9cb3aa48c716f3459e2c585609a22918558f2367e627e7b3'),
    ('piper-voices/ne_NP-google-medium.onnx', P + 'google/medium/', '4c917f2346a79d2f8d66eac1ecf5e7ca88777036e5930564d514c1e01f1e833c'),
    ('piper-voices/ne_NP-google-medium.onnx.json', P + 'google/medium/', 'c4cb91feaa283cb56527ae47b4737eadc518e8d5c6e310d6eb6addb711ffe355'),
]


def sha(path):
    with open(path, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def fetch(url, path):
    with urllib.request.urlopen(url, timeout=60) as r, open(path, 'wb') as f:
        total, done, shown = int(r.headers.get('Content-Length') or 0), 0, -1
        while block := r.read(1 << 20):
            f.write(block); done += len(block)
            pct = done * 10 // total * 10 if total else 0
            if pct != shown: print(f'  {pct}%', end=' ', flush=True); shown = pct
    print()


for rel, base, want in FILES:
    path = os.path.join(HERE, *rel.split('/')); name = os.path.basename(path)
    if os.path.isfile(path) and sha(path) == want: print('Already here:', name); continue
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        print('Downloading', name, flush=True)
        try:
            fetch(base + name, path + '.part')
            if sha(path + '.part') != want: raise OSError('the file arrived damaged')
            os.replace(path + '.part', path); break
        except OSError as e:
            print('  Problem:', e); time.sleep(3)
    else: sys.exit(f'Could not download {name}. Check the internet connection and run setup again.')
