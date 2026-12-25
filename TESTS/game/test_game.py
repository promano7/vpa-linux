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


class PlanetSimulator(GameTest):
    """F6."""

    def simulate(self, *keys, **planet):
        g = self.game(race=4)
        p = dict(colonists=1000, natives=5000, Nrace=1, Ngovt=5)
        p.update(planet)
        g.planet(10, 2000, 2000, **p)
        return g.play('Return', 'F6', *keys)[-1]

    def test_growth_is_shown_in_clans(self):
        s = self.simulate(Nstat=80, Cstat=100)
        # siguiente turno: 520000 nativos y 105000 colonos
        self.assertEqual(s.text_at(496, 68), ' Pop. : 520000')
        self.assertEqual(s.text_at(496, 100), ' Pop. : 105000')
        self.assertEqual(s.text_at(168, 68), 'growth: 200 Clans')
        self.assertEqual(s.text_at(168, 100), 'growth: 50 Clans')

    def test_pillage_casualties(self):
        for clans, nat_left, col_left in ((1000, 680, 780), (1001, 680, 780)):
            with self.subTest(clans=clans):
                s = self.simulate('k', Nstat=50, Cstat=50,
                                  natives=clans, colonists=clans)
                self.assertEqual(s.text_at(496, 68), ' Pop. : %d00' % nat_left)
                self.assertEqual(s.text_at(496, 100), ' Pop. : %d00' % col_left)

    def test_goes_on_after_the_colonists_die_out(self):
        s = self.simulate('k', '+', '+', colonists=10, Nstat=50, Cstat=50)
        self.assertEqual(s.text_at(496, 100), 'no Colonists')


if __name__ == '__main__':
    unittest.main()
