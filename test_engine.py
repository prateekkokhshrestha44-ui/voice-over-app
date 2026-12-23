"""Run: ~/lemo-opuscar/.venv/bin/python test_engine.py"""
import io, os, re, tempfile, unittest, engine
import numpy as np, soundfile as sf
words = lambda s: re.findall(r'\w+', s)
class T(unittest.TestCase):
    def test_no_words_lost(self):
        t = 'Hello there. "Is it on?" Yes!\n\nNew part, ' + 'a long phrase, ' * 60 + 'end.\n---\n' + 'x' * 700
        c = engine.split_script(t)
        self.assertEqual(''.join(words(' '.join(a for a, _ in c))), ''.join(words(t)))
        self.assertTrue(all(len(a) <= 300 for a, _ in c))
    def test_pauses(self):
        self.assertEqual(engine.split_script('One. Two.\nThree.'), [('One. Two.', .6), ('Three.', .6)])
    def test_check(self):
        self.assertIsNone(engine.check('Hi', 'bm_george', 1))
        for bad in [('  ', 'bm_george', 1), ('नमस्ते', 'bm_george', 1), ('namaste', 'hm_omega', 1, 'ne'), ('नमस्ते', 'bm_george', 1, 'hi'), ('Hi', 'nope', 1), ('Hi', 'bm_george', 3), ('Hi', 'bm_george', float('nan'))]:
            self.assertTrue(engine.check(*bad))
    def test_own_pauses(self):
        P, S, E = engine.MY_PARAGRAPH, engine.MY_SENTENCE, engine.MY_ELLIPSIS
        self.assertEqual(engine.split_own('One day. "Is it on?" Yes!\nThen I looked... and it was off.'),
            [('One day.', S), ('"Is it on?', S), ('Yes!', P), ('Then I looked,', E), ('and it was off.', P)])
        t = 'Wait... ' + 'word ' * 90 + 'end…\n\n...\nNew, line'
        self.assertEqual(words(' '.join(a for a, _ in engine.split_own(t))), words(t))
    def test_new_recording_replaces_old(self):
        def tone(hz, secs):
            b = io.BytesIO(); sf.write(b, .3 * np.sin(np.arange(24000 * secs) * hz * 6.283 / 24000), 24000, format='WAV'); return b.getvalue()
        real = engine.MY_VOICE
        with tempfile.TemporaryDirectory() as d:
            engine.MY_VOICE = os.path.join(d, 'my-voice', 'recording.wav')
            read = lambda: open(engine.MY_VOICE, 'rb').read()
            try:
                self.assertIsNone(engine.save_recording(tone(200, 10))); first = read()
                for bad in (tone(300, 3), b'not audio'):          # a failed attempt must not lose the good one
                    self.assertTrue(engine.save_recording(bad)); self.assertEqual(read(), first)
                self.assertIsNone(engine.save_recording(tone(400, 12))); self.assertNotEqual(read(), first)
                self.assertEqual(os.listdir(os.path.dirname(engine.MY_VOICE)), ['recording.wav'])
            finally: engine.MY_VOICE = real
    def test_devanagari(self):
        self.assertIsNone(engine.check('नमस्ते', 'ne-google-8', 1, 'ne'))
        c = engine.split_script('यो पहिलो वाक्य हो। यो दोस्रो हो।', 20)
        self.assertEqual([a for a, _ in c], ['यो पहिलो वाक्य हो।', 'यो दोस्रो हो।'])
unittest.main()
