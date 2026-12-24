"""Voice Over app: a small web page served only to this computer. Run start.command (Mac) or start.bat (Windows)."""
import json, os, re, sys, threading, time, traceback, uuid, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, unquote
import engine

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'outputs')                    # saved voice overs
NEW = os.path.join(OUT, 'unsaved'); os.makedirs(NEW, exist_ok=True)      # the latest one, until it is saved or replaced
PORT = int(os.environ.get('PORT', 8765))
HOSTS = {f'localhost:{PORT}', f'127.0.0.1:{PORT}'}
NAME = re.compile(r'[a-z0-9-]+\.(mp3|wav)')
jobs = {}


def find(file):
    return next((p for d in (OUT, NEW) if os.path.isfile(p := os.path.join(d, file))), None)


def borrowed(lang):
    """None: no recording to use. '': recorded in this language. Otherwise the language of the recording used instead ('?' if unknown)."""
    p = engine.recording('me', lang)
    if not p: return None
    l = os.path.relpath(p, engine.MY_VOICES).split(os.sep)[0]
    return '' if l == lang else l if l in engine.LANGS else '?'


def unsaved():
    return [f for f in os.listdir(NEW) if NAME.fullmatch(f)]


def keep(name):
    """Saves a voice over: it moves out of the unsaved folder, so the next one does not delete it."""
    for f in (name + '.mp3', name + '.wav'):
        if os.path.isfile(os.path.join(NEW, f)): os.replace(os.path.join(NEW, f), os.path.join(OUT, f))
    return find(name + '.mp3') is not None


def forget(files):
    for f in files:
        try: os.unlink(os.path.join(NEW, f))
        except OSError: pass                             # saved in the meantime, or still being played


def run(job, text, voice, speed, lang, pauses):
    try:
        old = unsaved()
        slug = '-'.join(re.findall(r'[a-z0-9]+', text.lower())[:5])[:40] or 'voice-over'
        name = f"{time.strftime('%Y-%m-%d-%H%M%S')}-{slug}-{job['id'][:4]}"
        secs = engine.make(text, voice, speed, os.path.join(NEW, name), lang, pauses,
                           lambda d, t: job.update(done=d, total=t))
        forget(old)                                      # only now that the new one is ready
        job.update(name=name, seconds=round(secs, 1), state='ready')
    except engine.Problem as e:
        job.update(state='failed', error=str(e))
    except Exception:
        traceback.print_exc()
        job.update(state='failed', error='Something went wrong while making the audio. The details are in the window the app was started from.')


class App(BaseHTTPRequestHandler):
    def reply(self, code, body, kind='application/json', extra=()):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in (('Content-Type', kind), ('Content-Length', len(body)), ('Cache-Control', 'no-store'), *extra):
            self.send_header(k, str(v))
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)

    def allowed(self):          # other websites open in the browser must not be able to use this app
        origin = self.headers.get('Origin')
        return self.headers.get('Host') in HOSTS and (not origin or origin.removeprefix('http://') in HOSTS)

    def do_GET(self):
        if not self.allowed(): return self.reply(403, {'error': 'Not allowed'})
        path, _, query = self.path.partition('?'); path, query = unquote(path), dict(parse_qsl(query))
        if path == '/':
            return self.reply(200, open(os.path.join(HERE, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if path == '/api/voices':
            return self.reply(200, {'mine': {l: borrowed(l) for l in engine.LANGS}, 'saved': {l: engine.saved_voices(l) for l in engine.LANGS}, 'langs': engine.LANGS, 'voices':
                {l: [{'id': i, 'name': n, 'about': a} for i, n, a in v] for l, v in engine.VOICES.items()}})
        if path == '/my-voice.wav' and query.get('lang') in engine.LANGS and (p := engine.recording(query.get('voice', 'me'), query['lang'])):
            return self.audio(p)
        if path.startswith('/api/jobs/'):
            job = jobs.get(path.rsplit('/', 1)[1])
            return self.reply(200, job) if job else self.reply(404, {'error': 'Not found'})
        if path == '/api/recent':
            files = [(f[:-4], saved) for d, saved in ((OUT, True), (NEW, False)) for f in os.listdir(d) if f.endswith('.mp3')]
            return self.reply(200, [{'name': n, 'saved': s} for n, s in sorted(files, reverse=True)[:10]])
        if path.startswith('/audio/') and NAME.fullmatch(path[7:]) and find(path[7:]):
            return self.audio(find(path[7:]))
        self.reply(404, {'error': 'Not found'})

    do_HEAD = do_GET

    def audio(self, name):      # browsers (Safari above all) need byte ranges to play and seek
        data = open(name, 'rb').read()
        kind = 'audio/mpeg' if name.endswith('mp3') else 'audio/wav'
        m = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        if m and int(m[1]) < len(data):
            a, b = int(m[1]), min(int(m[2] or len(data)), len(data) - 1)
            return self.reply(206, data[a:b + 1], kind, [('Accept-Ranges', 'bytes'), ('Content-Range', f'bytes {a}-{b}/{len(data)}')])
        self.reply(200, data, kind, [('Accept-Ranges', 'bytes')])

    def do_POST(self):
        if not self.allowed(): return self.reply(403, {'error': 'Not allowed'})
        if self.path == '/api/my-voice':
            size, lang = int(self.headers.get('Content-Length', 0)), self.headers.get('X-Lang')
            if lang not in engine.LANGS: return self.reply(400, {'error': 'Please choose a language from the list.'})
            if size > 50_000_000: return self.reply(413, {'error': 'That file is too big. Please use a clip of about 20 seconds.'})
            problem = engine.save_recording(self.rfile.read(size), lang, unquote(self.headers.get('X-Script', '')))
            return self.reply(400, {'error': problem}) if problem else self.reply(200, {'ok': True})
        if self.path.startswith('/api/save/'):
            name = self.path[10:]
            ok = NAME.fullmatch(name + '.mp3') and keep(name)
            return self.reply(200, {'ok': True}) if ok else self.reply(404, {'error': 'This voice over is no longer there. A newer one replaced it.'})
        if self.path in ('/api/save-voice', '/api/delete-voice'):
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 10_000))); lang, value = d['lang'], str(d['value'])
                if lang not in engine.LANGS: raise ValueError
            except (ValueError, KeyError, TypeError): return self.reply(400, {'error': 'The request was not understood.'})
            if self.path == '/api/delete-voice':
                return self.reply(200, {'ok': True}) if engine.delete_voice(lang, value) else self.reply(404, {'error': 'This saved voice is no longer there.'})
            new, problem = engine.save_voice(lang, value)
            return self.reply(400, {'error': problem}) if problem else self.reply(200, {'id': new})
        if self.path != '/api/make': return self.reply(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length', 0))
            if size > 1_000_000: return self.reply(413, {'error': 'This script is too long.'})
            d = json.loads(self.rfile.read(size))
            text, voice, speed, lang, pauses = str(d['text']), str(d['voice']), float(d['speed']), str(d['lang']), float(d.get('pauses', 1))
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {'error': 'The request was not understood.'})
        problem = engine.check(text, voice, speed, lang, pauses)
        if problem: return self.reply(400, {'error': problem})
        job = jobs[uuid.uuid4().hex] = {'state': 'working', 'done': 0, 'total': 0}
        job['id'] = next(k for k, v in jobs.items() if v is job)
        threading.Thread(target=run, args=(job, text, voice, speed, lang, pauses), daemon=True).start()
        self.reply(200, job)

    def log_message(self, *a): pass


if __name__ == '__main__':
    url = f'http://localhost:{PORT}'
    try:
        srv = ThreadingHTTPServer(('127.0.0.1', PORT), App)
    except OSError:
        print('Voice Over is already running, or port', PORT, 'is in use. Opening', url)
        webbrowser.open(url); sys.exit()
    print(f'Voice Over is running at {url}\nKeep this window open while you use it. Press Control+C to stop.')
    if '--no-open' not in sys.argv: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
