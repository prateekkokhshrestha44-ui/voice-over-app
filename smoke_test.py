"""Makes real audio with each kind of voice, to check an installation. Add --own to include "My voice", using a computer voice as the recording."""
import os, sys, tempfile, time
import engine
T = {'en': 'Hello there. This is a short test of the voice over app.', 'hi': 'नमस्ते। यह एक छोटा परीक्षण है।', 'ne': 'नमस्ते। यो एउटा सानो परीक्षण हो।'}
LONG = 'Have you ever watched rain slide down a window? Each drop waits, then suddenly runs, joining others on the way. Nobody plans it, and yet it always finds a path.'
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    jobs = [('en', 'bm_george'), ('hi', 'hm_omega'), ('ne', 'ne-chitwan-0'), ('ne', 'ne-google-8')]
    if '--own' in sys.argv:
        engine.make(LONG, 'am_michael', 1, os.path.join(d, 'ref'))
        engine.MY_VOICES = os.path.join(d, 'my-voice')
        with open(os.path.join(d, 'ref.mp3'), 'rb') as f: problem = engine.save_recording(f.read(), 'en')
        assert not problem, problem
        engine.make(T['ne'] * 5, 'ne-chitwan-0', 1, os.path.join(d, 'ref-ne'), 'ne')
        with open(os.path.join(d, 'ref-ne.mp3'), 'rb') as f: problem = engine.save_recording(f.read(), 'ne', T['ne'] * 5)
        assert not problem, problem
        jobs += [('en', 'me'), ('hi', 'me'), ('ne', 'me')]
    for lang, voice in jobs:
        t = time.time(); assert not (p := engine.check(T[lang], voice, 1, lang)), p
        secs = engine.make(T[lang], voice, 1, os.path.join(d, f'{lang}-{voice}'), lang)
        assert 1 < secs < 20, f'{voice} made {secs} seconds of audio'
        print(f'OK  {lang}  {voice}: {secs:.1f} s of audio in {time.time() - t:.0f} s', flush=True)
    for w in (engine.clone, engine.piper, engine.swar, engine.vox):
        if w.timer: w.timer.cancel()
        w.close()
