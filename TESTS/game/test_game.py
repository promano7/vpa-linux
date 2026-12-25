"""Pruebas de punta a punta de VPA sobre partidas sinteticas (make game-test)."""
import unittest

from vpagame import Game


class GameTest(unittest.TestCase):
    def game(self, **kw):
        g = Game(**kw)
        self.addCleanup(g.close)
        return g


class Smoke(GameTest):
    def test_starts_shows_a_planet_and_saves(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        steps = g.play('Return', 'alt+x')
        self.assertEqual(steps[1].text_at(496, 72), 'Planet 10')
        self.assertTrue(g.exited)
        self.assertEqual(list(g.saved_storms()), [10])


if __name__ == '__main__':
    unittest.main()
