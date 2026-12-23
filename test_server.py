"""Unsaved voice overs disappear when a new one is made; saved ones stay. Uses a stand-in for the voice engine."""
import os, tempfile, unittest, server


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.real = server.OUT, server.NEW, server.engine.make
        server.OUT = self.d.name; server.NEW = os.path.join(self.d.name, 'unsaved'); os.makedirs(server.NEW)
        server.engine.make = self.make; self.fail_next = False

    def tearDown(self):
        server.OUT, server.NEW, server.engine.make = self.real; self.d.cleanup()

    def make(self, text, voice, speed, base, *a):
        if self.fail_next: raise RuntimeError('expected in this test')
        for x in ('.wav', '.mp3'): open(base + x, 'w').close()
        return 1

    def go(self, text):
        job = {'id': text * 4}; server.run(job, text, 'v', 1, 'en', 1); return job

    def test_saved_stay_unsaved_go(self):
        open(os.path.join(server.OUT, 'older.mp3'), 'w').close()             # made before this feature: counts as saved
        a = self.go('a')['name']; self.assertTrue(server.keep(a))
        b = self.go('b')['name']; self.assertTrue(server.find(b + '.mp3'))
        c = self.go('c')['name']
        self.assertIsNone(server.find(b + '.mp3')); self.assertIsNone(server.find(b + '.wav')); self.assertFalse(server.keep(b))
        for n in (a + '.mp3', a + '.wav', c + '.mp3', c + '.wav', 'older.mp3'): self.assertTrue(server.find(n), n)

    def test_failure_keeps_the_last_one(self):
        a = self.go('a')['name']; self.fail_next = True
        self.assertEqual(self.go('b')['state'], 'failed'); self.assertTrue(server.find(a + '.mp3'))


unittest.main()
