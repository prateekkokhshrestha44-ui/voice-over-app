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
        real = engine.MY_VOICES
        with tempfile.TemporaryDirectory() as d:
            engine.MY_VOICES = d
            read = lambda v='me', l='ne': open(engine.recording(v, l), 'rb').read()
            files = lambda l='ne': sorted(os.listdir(os.path.join(d, l)))
            try:
                self.assertIsNone(engine.save_recording(tone(200, 10), 'ne')); first = read()
                for bad in (tone(300, 3), b'not audio'):          # a failed attempt must not lose the good one
                    self.assertTrue(engine.save_recording(bad, 'ne')); self.assertEqual(read(), first)
                self.assertIsNone(engine.save_recording(tone(400, 12), 'ne', 'नमस्ते')); second = read(); self.assertNotEqual(second, first)
                self.assertEqual(files(), ['recording.txt', 'recording.wav'])
                self.assertEqual(read(l='en'), second)                                 # borrowed until there is an English one
                self.assertIsNone(engine.save_recording(tone(250, 10), 'en'))
                self.assertNotEqual(read(l='en'), second); self.assertEqual(read(), second)          # each language keeps its own
                v, problem = engine.save_voice('ne', '  Calm   voice '); self.assertIsNone(problem)
                self.assertTrue(engine.save_voice('ne', 'calm voice')[1]); self.assertTrue(engine.save_voice('ne', ' ')[1]); self.assertTrue(engine.save_voice('hi', 'x')[1])
                self.assertIsNone(engine.save_recording(tone(500, 10), 'ne'))
                self.assertEqual(files(), sorted(['recording.wav', v[3:] + '.json', v[3:] + '.txt', v[3:] + '.wav']))
                self.assertEqual(read(v), second); self.assertEqual(engine.saved_voices('ne'), [{'id': v, 'name': 'Calm voice'}])
                for wrong in ('me', 'me-../../x', 'me-00000000'): self.assertFalse(engine.delete_voice('ne', wrong))
                self.assertTrue(engine.delete_voice('ne', v)); self.assertEqual(files(), ['recording.wav'])
            finally: engine.MY_VOICES = real
    def test_nepali_needs_nepali(self):
        real = engine.MY_VOICES
        with tempfile.TemporaryDirectory() as d:
            engine.MY_VOICES = d; os.makedirs(os.path.join(d, 'en')); open(os.path.join(d, 'en', 'recording.wav'), 'w').close()
            try: self.assertIsNone(engine.recording('me', 'ne')); self.assertTrue(engine.recording('me', 'hi'))
            finally: engine.MY_VOICES = real
    def test_devanagari(self):
        self.assertIsNone(engine.check('नमस्ते', 'ne-google-8', 1, 'ne'))
        c = engine.split_script('यो पहिलो वाक्य हो। यो दोस्रो हो।', 20)
        self.assertEqual([a for a, _ in c], ['यो पहिलो वाक्य हो।', 'यो दोस्रो हो।'])
unittest.main()
