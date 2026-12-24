"""Fetches the voice models (about 2.4 GB, on a Mac 5.6 GB) and checks each file. Safe to run again: finished files are kept."""
import hashlib, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
K = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
S = 'https://huggingface.co/Aarjan/swar/resolve/8ca6f1bbc9da567d92158822e24673c2084e7e86/'
C = 'https://huggingface.co/charactr/vocos-mel-24khz/resolve/0feb3fdd929bcd6649e0e7c5a688cf7dd012ef21/'
V = 'https://huggingface.co/mlx-community/VoxCPM2-8bit/resolve/d52725898a0675703f7f9ddc5a4d1a3cdbb99032/'
P = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/ne/ne_NP/'
FILES = [
    ('models/kokoro-v1.0.onnx', K, '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),
    ('models/voices-v1.0.bin', K, 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'),
    ('piper-voices/ne_NP-chitwan-medium.onnx', P + 'chitwan/medium/', '093c497b0cbe9385bb3af2f2cf3fbc400fe1e07803b2ab43e369c49991ba7e82'),
    ('piper-voices/ne_NP-chitwan-medium.onnx.json', P + 'chitwan/medium/', '809d4d4b8656e85d9cb3aa48c716f3459e2c585609a22918558f2367e627e7b3'),
    ('piper-voices/ne_NP-google-medium.onnx', P + 'google/medium/', '4c917f2346a79d2f8d66eac1ecf5e7ca88777036e5930564d514c1e01f1e833c'),
    ('piper-voices/ne_NP-google-medium.onnx.json', P + 'google/medium/', 'c4cb91feaa283cb56527ae47b4737eadc518e8d5c6e310d6eb6addb711ffe355'),
    # Nepali in your own voice
    ('models/swar/swar.pt', S + 'podvoices_ema.pt', 'b932ea211288795a4a07749b84b51622b2c181cd29343f56f2a5c85598875b53'),
    ('models/swar/vocab.txt', S, 'd3a5ff6aac12ea4fb50628a66a97b20c1e83b9e5ca356e5afae17b511cda96df'),
    ('models/swar/kriti/kriti_ctc.onnx', S + 'kriti_onnx/', '7c6d0d46004803be2a8c354177a060be99952bb9d346ec58c4fa125355d8663c'),
    ('models/swar/kriti/kriti_melfb.npy', S + 'kriti_onnx/', '51f1a5679598b112e1f075ad0fe1a50bbe0e7bc25aa50374b6180609eec47402'),
    ('models/swar/kriti/kriti_ne_vocab.json', S + 'kriti_onnx/', '0abd405715dd7624c14bb789947216f8c26596245d15f418e53a625cfcc4a58c'),
    ('models/swar/vocos/config.yaml', C, 'da9033922f969a47f0c160010226919e59f27761fd5066f3828d46de6650b0fc'),
    ('models/swar/vocos/pytorch_model.bin', C, '97ec976ad1fd67a33ab2682d29c0ac7df85234fae875aefcc5fb215681a91b2a'),
]
if sys.platform == 'darwin': FILES += [               # English and Hindi in your own voice; Windows uses Chatterbox instead
    ('models/voxcpm2/config.json', V, '005406ee534a26bc1821055f8c38ffa46fa6c3d3362bd04af5673a44689d92b8'),
    ('models/voxcpm2/tokenizer.json', V, 'f8984687e4a92a3503d521396d454b7d68e9fdaab2a0288eb3536c7c1aa4bc20'),
    ('models/voxcpm2/tokenizer_config.json', V, '466575c55f0cf49530666c2e46ed14f26237dbd227ba7f4bb3bbec93df90edfc'),
    ('models/voxcpm2/special_tokens_map.json', V, '068594063e37662c02b21acf42ebb334ef6a74fb810e68a2368f88f08351de76'),
    ('models/voxcpm2/model.safetensors', V, 'c07c59aca742fe8f53384a3da4d8a3b3fd98ddc77066dd4bd35b51e08c34a72f'),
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
            fetch(base + name if base.endswith('/') else base, path + '.part')
            if sha(path + '.part') != want: raise OSError('the file arrived damaged')
            os.replace(path + '.part', path); break
        except OSError as e:
            print('  Problem:', e); time.sleep(3)
    else: sys.exit(f'Could not download {name}. Check the internet connection and run setup again.')
