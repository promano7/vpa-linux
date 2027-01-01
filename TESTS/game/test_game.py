"""Pruebas de punta a punta de VPA sobre partidas sinteticas (make game-test)."""
import os
import struct
import unittest

from vpagame import Game

CONN = 8            # color de las conexiones entre planetas (cConn)
PILL_SUP, PILL_MC = (596, 296), (596, 312)      # columna Pill: de la ficha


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


class Pillage(GameTest):
    """Prevision del saqueo en la ficha de la nave y en la linea F del mapa.

    Cuentas de HOST y PHost: 1 mc y 1 suministro por cada 100 clanes; muere el
    20 % (redondeado hacia arriba) mas 120 clanes de nativos y 20 de colonos.
    """

    def pillaged(self, planet={}, ship={}):
        g = self.game(race=4)
        p = dict(colonists=1000, natives=5000, Nrace=1, Ngovt=5, supplies=50,
                 funds=100, Cstat=50, Nstat=50)
        p.update(planet)
        g.planet(10, 2000, 2000, **p)
        s = dict(mission=9, supplies=30, credits=500)
        s.update(ship)
        g.ship(20, 2000, 2000, **s)
        steps = g.play('F', 'Return', '1')
        ship = steps[3]
        return (int(ship.text_at(*PILL_SUP)), int(ship.text_at(*PILL_MC)),
                steps[2].text_at(5, 5), steps[2].text_at(5, 13))

    def test_own_planet_counts_the_ship_money_once(self):
        # 50+60 suministros al hueco de 170; 100+60 mc
        sup, mc, total, _ = self.pillaged()
        self.assertEqual((sup, mc), (30 + 110, 500 + 160))
        self.assertIn('$: 660 | S: 140', total)

    def test_foreign_planet_keeps_the_supplies_already_on_board(self):
        sup, mc, total, _ = self.pillaged(planet={'owner': 5})
        self.assertEqual((sup, mc), (30 + 110, 500 + 160))
        self.assertIn('$: 0 | S: 0', total)     # la nave se lo lleva todo

    def test_supplies_that_do_not_fit_are_sold(self):
        # carga 200: 160 de tritanio y 30 suministros dejan sitio para 10
        for owner in (4, 5):
            with self.subTest(owner=owner):
                sup, mc, _, _ = self.pillaged({'owner': owner}, {'T': 160})
                self.assertEqual((sup, mc), (40, 500 + 160 + 100))

    def test_ship_holds_10000_mc_at_most(self):
        sup, mc, total, _ = self.pillaged({'owner': 5}, {'credits': 9900})
        self.assertEqual((sup, mc), (140, 10000))
        self.assertIn('$: 60 | S: 0', total)

    def test_the_next_ship_takes_what_is_left(self):
        g = self.game(race=4)
        g.planet(10, 2000, 2000, owner=5, colonists=1000, natives=5000, Nrace=1,
                 Ngovt=5, supplies=50, funds=100, Cstat=50, Nstat=50)
        g.ship(20, 2000, 2000, mission=9, credits=9900)
        g.ship(21, 2000, 2000, credits=5)
        ship = g.play('Return', '2')[2]
        self.assertEqual(ship.text_at(496, 72), 'Ship 21')
        self.assertEqual(ship.text_at(*PILL_MC), '65')

    def test_native_casualties(self):
        # 5000 - (1000 + 120)
        self.assertIn('N: 3880 Hum', self.pillaged({'owner': 5})[3])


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


class Connections(GameTest):
    """Ctrl-L: conexiones entre planetas a la distancia escrita."""

    def play(self, *keys):
        g = self.game()
        g.planet(10, 2000, 2000)
        g.planet(11, 2040, 2000)
        g.planet(12, 2000, 2150)
        return [len(s.lines(CONN)) for s in g.play(*keys)]

    def test_distance_is_kept_when_the_map_is_redrawn(self):
        n = self.play('ctrl+l', '1', '6', '0', 'Return', 'F', 'F')
        self.assertEqual(n[5:], [3, 3, 3])

    def test_l_hides_and_shows_them(self):
        n = self.play('ctrl+l', '1', '6', '0', 'Return', 'L', 'F', 'L')
        self.assertEqual(n[5:], [3, 0, 0, 3])

    def test_zero_goes_back_to_the_usual_distance(self):
        # la de siempre es la de warp 9 (81 al): solo une 10 y 11
        n = self.play('ctrl+l', '1', '6', '0', 'Return', 'ctrl+l', '0', 'Return', 'F')
        self.assertEqual(n[-2:], [1, 1])

    def test_escape_changes_nothing(self):
        n = self.play('ctrl+l', 'Escape', 'F')
        self.assertEqual(n[-1], 0)

    def test_enter_alone_repeats_the_last_distance(self):
        n = self.play('ctrl+l', '1', '6', '0', 'Return', 'ctrl+l', 'Return', 'F')
        self.assertEqual(n[-1], 3)


class IonStorms(GameTest):
    """Registro 17 de UTIL.DAT (PHost 4.0j y posteriores)."""

    def storm(self, g, sid, x, y, volt=160, head=45, warp=4, radius=120, grow=1):
        g.util_record(17, sid, x, y, volt, head, warp, radius, volt // 50 + 1, grow)

    def test_storm_is_read(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        self.storm(g, 3, 2100, 2200)
        self.storm(g, 4, 1900, 1800, volt=80, grow=0)
        g.play('alt+x')
        s = g.saved_storms()[10]
        self.assertEqual(sorted(s), [3, 4])
        self.assertEqual(s[3], dict(x=2100, y=2200, radius=120, voltage=160, heading=45,
                                    warp=4, grow=True, px1=-1, py1=-1, px2=-1, py2=-1))
        self.assertEqual((s[4]['voltage'], s[4]['grow']), (80, False))

    def test_previous_positions_are_those_of_the_same_storm(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        self.storm(g, 3, 2100, 2200)
        self.storm(g, 4, 1900, 1800)
        g.play('alt+x')
        g.next_turn()
        # en otro orden, y la 3 ya no esta: tiene que desaparecer del mapa
        self.storm(g, 7, 2300, 2300)
        self.storm(g, 4, 1910, 1810)
        g.play('alt+x')
        s = g.saved_storms()[11]
        self.assertEqual(sorted(s), [4, 7])
        self.assertEqual((s[4]['x'], s[4]['px1'], s[4]['px2']), (1910, 1900, -1))
        self.assertEqual(s[7]['px1'], -1)

    def test_reading_the_same_turn_again_keeps_the_previous_position(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        self.storm(g, 4, 1900, 1800)
        g.play('alt+x')
        g.next_turn()
        self.storm(g, 4, 1910, 1810)
        g.play('alt+x')
        g.play('alt+x')
        self.assertEqual(g.saved_storms()[11][4]['px1'], 1900)
        g.play('alt+x', options=['/M'])
        self.assertEqual(g.saved_storms()[11][4]['px1'], 1900)

    def test_the_forecast_does_not_promise_where_the_centre_will_be(self):
        """La velocidad y el rumbo los sortea el host: la cruz es lo probable."""
        g = self.game(race=3)
        g.planet(10, 2000, 2000)
        g.phost()
        self.storm(g, 4, 1900, 1800)
        texts = [(e[1], e[2], e[4]) for e in g.play('Return', 'alt+o')[2] if e[0] == 'T']
        lines = [t for x, y, t in texts]
        i = lines.index('Cross:')
        self.assertEqual(lines[i + 1], ' likely centre')
        ys = [y for x, y, t in texts[:i + 3]]
        self.assertEqual(ys, sorted(ys))
        self.assertGreater(ys[i + 2], ys[i + 1] + 8)        # las teclas, aparte
        for x, y, t in texts:
            self.assertLessEqual(x + 8 * len(t), 640, t)

    def test_dead_or_impossible_storms_are_ignored(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        self.storm(g, 5, 2000, 2100, volt=0)
        self.storm(g, 51, 2000, 2100)
        self.storm(g, 0, 2000, 2100)
        g.play('alt+x')
        self.assertEqual(g.saved_storms()[10], {})


class Alchemy(GameTest):
    """Prevision (F) de un Merlin: 3 suministros dan 1 kt de mineral."""

    def forecast(self, fcode, phost, supplies=101):
        g = self.game()
        g.planet(10, 2000, 2000)
        if phost:
            g.phost()
        g.ship(20, 2000, 2000, hull=105, fcode=fcode, supplies=supplies,
               T=1, D=2, M=3)
        # la linea F suma lo del planeta (nada) y lo de sus naves
        line = g.play('F', 'Return')[2].text_at(5, 5)
        self.assertRegex(line, r'^N: 100 \| T: ')
        v = dict(field.split(': ') for field in line.split(' | '))
        return tuple(int(v[k]) for k in 'TDMS')

    def test_without_friendly_code_makes_the_three_minerals(self):
        # 101 suministros: 33 kt, 11 de cada uno, y sobran 2
        for phost in (False, True):
            with self.subTest(phost=phost):
                self.assertEqual(self.forecast(b'xyz', phost), (12, 13, 14, 2))

    def test_the_kilotons_left_over_go_to_tritanium_and_duranium(self):
        for phost in (False, True):
            with self.subTest(phost=phost):
                self.assertEqual(self.forecast(b'xyz', phost, 96), (12, 13, 13, 0))

    def test_one_mineral(self):
        for fcode, made in ((b'alt', (34, 2, 3, 2)), (b'ald', (1, 35, 3, 2)),
                            (b'alm', (1, 2, 36, 2))):
            with self.subTest(fcode=fcode):
                self.assertEqual(self.forecast(fcode, True), made)

    def test_all_but_one_mineral_is_only_for_phost(self):
        for fcode, made in ((b'nat', (1, 19, 19, 2)), (b'nad', (18, 2, 19, 2)),
                            (b'nam', (18, 18, 3, 2))):
            with self.subTest(fcode=fcode):
                self.assertEqual(self.forecast(fcode, True), made)
                self.assertEqual(self.forecast(fcode, False), (12, 13, 14, 2))

    def test_NAL_does_nothing(self):
        self.assertEqual(self.forecast(b'NAL', True), (1, 2, 3, 101))


class Bioscan(GameTest):
    """Nativos de un planeta ajeno, del mensaje de HOST y de UTIL.DAT.

    La 3.70 de DOS dejo de entender "No Native Life" y la 3.72 lo arreglo; el
    port, que sale de la 3.67, siempre lo ha entendido.
    """

    def message(self, race, natives):
        g = self.game()
        g.planet(10, 2000, 2000)
        g.xy[11] = (2010, 2000)
        g.message('(-z0011)<<< BIO SCANNER REPORT >>>', '', 'Planet 11',
                  'Planet ID# 11', race, '', '', 'Population', natives,
                  'Climate = 40')
        g.play('alt+x')
        return g.saved_natives()[11]

    def test_natives_in_the_message(self):
        self.assertEqual(self.message('Humanoid', '50000 natives'), (1, 500, 60))

    def test_no_natives_in_the_message(self):
        self.assertEqual(self.message('No Native Life', '0')[0], 0)

    def test_natives_in_util_dat(self):
        g = self.game()
        g.planet(10, 2000, 2000)
        g.xy[11] = (2010, 2000)
        g.util_record(23, 11, 9, 20000, 0, 40)
        g.play('alt+x')
        self.assertEqual(g.saved_natives()[11], (9, 200, 60))


class MinesUnderAStorm(GameTest):
    """IonStormsHideMines: nadie ve un campo si una tormenta mayor que el le
    tapa el centro. Que el host no informe de el no quiere decir que ya no este."""

    def mines_left(self, storm=None, before=None, again=False, **pconfig):
        """Campos que quedan en el turno 11. Las tormentas son (x, y, radio):
        before, la del turno anterior; storm, la de ese turno."""
        g = self.game(race=3)
        g.pconfig = pconfig
        g.planet(10, 2000, 2000)
        g.ship(20, 2000, 2000, mission=2)
        g.phost()
        g.util_record(0, 7, 2100, 2000, 9, 900, 0, 0, 0, 2)     # radio 30
        self.storm(g, before)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        self.storm(g, storm)
        g.play('alt+x')
        if again:
            g.play('alt+x', options=['/M'])
        return g.saved_mines()[11]

    def storm(self, g, storm):
        if storm:
            x, y, radius = storm
            g.util_record(17, 4, x, y, 90, 45, 4, radius, 2, 1)

    def test_a_swept_field_is_forgotten(self):
        self.assertEqual(self.mines_left(), [])

    def test_a_field_hidden_by_a_storm_is_kept(self):
        self.assertEqual(self.mines_left((2090, 2000, 80)), [7])

    def test_a_storm_that_misses_the_centre_hides_nothing(self):
        self.assertEqual(self.mines_left((2190, 2000, 80)), [])

    def test_a_storm_smaller_than_the_field_hides_nothing(self):
        self.assertEqual(self.mines_left((2100, 2000, 20)), [])

    # PHost informa de las minas antes de mover las tormentas: cuenta donde
    # estaba la tormenta, no solo donde ha acabado.

    def test_a_storm_that_has_just_moved_away_hid_the_field(self):
        for again in (False, True):
            with self.subTest(again=again):
                self.assertEqual(self.mines_left((2100, 2091, 80), before=(2100, 2075, 80),
                                                 again=again), [7])

    def test_a_storm_that_has_just_shrunk_hid_the_field(self):
        self.assertEqual(self.mines_left((2100, 2000, 29), before=(2100, 2000, 31)), [7])

    def test_a_storm_that_has_just_died_hid_the_field(self):
        for again in (False, True):
            with self.subTest(again=again):
                self.assertEqual(self.mines_left(before=(2090, 2000, 80), again=again), [7])

    def test_a_storm_that_was_never_over_the_field_hides_nothing(self):
        self.assertEqual(self.mines_left((2190, 2000, 80), before=(2190, 2016, 80)), [])

    def test_the_host_may_not_hide_them(self):
        self.assertEqual(self.mines_left((2090, 2000, 80), IonStormsHideMines='No'), [])


class SweepersWithoutFuel(GameTest):
    """Una nave sin combustible no busca minas: que el host no informe de un
    campo que tiene cerca no quiere decir que ya no este."""

    def mines_left(self, *fleet, options=None):
        """fleet: (combustible antes, combustible ahora) de cada nave."""
        g = self.game(race=3)
        g.planet(10, 2000, 2000)
        g.phost()
        g.util_record(0, 7, 2100, 2000, 9, 900, 0, 0, 0, 2)     # radio 30
        for i, (before, _) in enumerate(fleet):
            g.ship(20 + i, 2000, 2000, mission=2, fuel=before)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        g.ships = []
        for i, (_, now) in enumerate(fleet):
            g.ship(20 + i, 2000, 2000, mission=2, fuel=now)
        g.play('alt+x')
        if options:
            g.play('alt+x', options=options)
        return g.saved_mines()[11]

    def test_a_field_near_a_ship_without_fuel_is_kept(self):
        self.assertEqual(self.mines_left((0, 0)), [7])

    def test_it_is_still_kept_when_reading_the_turn_again(self):
        self.assertEqual(self.mines_left((0, 0), options=['/M']), [7])

    def test_a_ship_that_spent_its_last_fuel_did_look(self):
        self.assertEqual(self.mines_left((15, 0)), [])

    def test_another_ship_with_fuel_is_enough(self):
        self.assertEqual(self.mines_left((0, 0), (100, 90)), [])


class MineExplosions(GameTest):
    """"Mine fields exploding!": dos mensajes con el mismo titulo."""

    def play(self, *lines, phost=False):
        g = self.game(race=3)
        g.planet(10, 2000, 2000)
        if phost:
            g.phost()
        g.message('(-m0000)<< Long Range Sensors >>', 'Mine fields exploding!', *lines)
        steps = g.play('Return', 'alt+x')
        self.assertEqual(steps[1].text_at(496, 72), 'Planet 10')
        return g

    def explosions(self, g):
        """Registros 29 (x1, y1, x2, y2, unidades) del UTILn.DAT que VPA hace
        con los mensajes cuando el host, HOST, no lo manda."""
        with open(os.path.join(g.game, 'UTIL3.DAT'), 'rb') as f:
            data = f.read()
        found, pos = [], 0
        while pos + 4 <= len(data):
            rtype, size = struct.unpack_from('<2h', data, pos)
            if rtype == 29:
                r = struct.unpack_from('<6hl', data, pos + 4)
                found.append((r[0], r[1], r[3], r[4], r[6]))
            pos += 4 + size
        return found

    def test_two_fields(self):
        g = self.play('Between ( 1430, 2011)', 'and ( 1474, 2120)',
                      ' 364 explosions detected!')
        self.assertNotIn('VPA.MSG line', g.stdout)
        self.assertEqual(self.explosions(g), [(1430, 2011, 1474, 2120, 364)])

    def test_rounding_losses_of_one_field(self):
        """Solo de PHost: VPA se paraba con "Bad line number"."""
        g = self.play('Detected 1 explosions', 'from minefield at (1345, 2073).',
                      phost=True)
        self.assertNotIn('VPA.MSG line', g.stdout)


class MinesDestroyMines(GameTest):
    """Las minas que explotan contra otro campo (registros 29 y 53 de UTIL.DAT)
    se descuentan si el host no vuelve a informar del campo despues."""

    def turn(self, *records, options=(), again=False, g=None):
        """Lee un turno con esos registros, en ese orden."""
        g = g or self.game(race=3)
        if not g.planets:
            g.planet(10, 2000, 2000)
        g.phost()
        for r in records:
            g.util_record(*r)
        g.play('alt+x')
        if again:
            g.play('alt+x', options=options)
        return g

    def units(self, g):
        """{Id: unidades} de los campos guardados en el ultimo turno, sin contar
        los calculados por sus explosiones (FieldsFoundByExplosions)."""
        return {r[0]: r[5] + (r[6] << 16) for r in g.saved_blocks(b'MINE')[g.turn]
                if not r[7] & 8}

    def field(self, units, cause=0):
        return (0, 120, 1430, 2011, 3, units, 0, 0, 0, cause)

    def blast(self, other, units):
        return (29, 1430, 2011, 120, 1474, 2120, other, units, 0)

    def test_two_blasts_destroy_a_field(self):
        g = self.game(race=3)
        g.message('(-l0120)<<< Sub Space Message >>>', '', 'From: Crucero 485',
                  'We have converted our', 'torpedoes into deep space mines',
                  'and laid them in a field centered', 'at ( 1430 ,  2011 )',
                  ' 1000 mines were laid', 'Mine field ID#  120 now contains',
                  ' 1000 mine units and is', ' 31 light years in radius')
        self.turn(self.field(1000), self.blast(84, 364), self.blast(96, 636), g=g)
        self.assertEqual(self.units(g), {120: 0})
        g.next_turn()
        self.turn(g=g)
        self.assertEqual(self.units(g), {})

    def test_what_is_left_of_a_field(self):
        g = self.turn(self.field(1000), self.blast(84, 364))
        self.assertEqual(self.units(g), {120: 636})

    def test_rounding_losses_count_too(self):
        g = self.turn(self.field(1000), self.blast(84, 364), (53, 1430, 2011, 120, 1, 0))
        self.assertEqual(self.units(g), {120: 635})

    def test_a_later_report_already_counts_them(self):
        g = self.turn(self.field(1000), self.blast(84, 364), self.field(636, 2))
        self.assertEqual(self.units(g), {120: 636})

    def test_reading_the_same_turn_again_does_not_count_them_twice(self):
        for options in ((), ('/M',)):
            g = self.turn(self.field(1000), self.blast(84, 364), again=True, options=options)
            self.assertEqual(self.units(g), {120: 636})

    def old_field(self, lost):
        """Un campo de 1000 del turno anterior del que hoy solo se sabe esto."""
        g = self.turn(self.field(1000))
        g.next_turn()
        return self.units(self.turn(self.blast(84, lost), g=g))

    def test_an_old_field_that_is_destroyed(self):
        self.assertEqual(self.old_field(950), {120: 0})        # decae un 5%

    def test_an_old_field_that_may_be_there_is_kept(self):
        self.assertEqual(self.old_field(364), {120: 1000})


class FieldsFoundByExplosions(GameTest):
    """Un campo que el host no ensena (una tormenta lo tapa) se descubre al
    estallar contra otro que si se ve: el registro 29 de UTIL.DAT da su Id y su
    centro, y los dos pierden minas a la vez hasta que dejan de solaparse. En ese
    momento su radio es la distancia entre centros menos el radio del otro."""

    HIDDEN = (2000, 2000, 84)
    EAST = (2100, 2000, 120)            # a 100 al
    NORTH = (2000, 2110, 121)           # a 110 al
    OWN, WEB, ESTIMATED = 3, 1, 8       # dueno, y bits de web

    def new_game(self):
        g = self.game(race=self.OWN)
        g.planet(10, 2000, 2000)
        g.phost()
        return g

    def report(self, g, field, units, owner=OWN, web=0):
        x, y, fid = field
        g.util_record(0, fid, x, y, owner, units, 0, web, 0, 2)

    def blast(self, g, a, b, units=300):
        g.util_record(29, *a, *b, units, 0)

    def found(self, g, fid=84):
        """(x, y, dueno, unidades, web, turno) del campo guardado, o None."""
        for r in g.saved_blocks(b'MINE')[g.turn]:
            if r[0] == fid:
                return (r[2], r[3], r[4], r[5] + (r[6] << 16), r[7], r[1])

    def one_blast(self, *keys, units=900, web=0):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, units, web=web)
        self.steps = g.play(*(keys or ('alt+x',)))
        return g

    def test_the_field_is_drawn_up_to_ours(self):
        x, y, owner, units, web, when = self.found(self.one_blast())
        self.assertEqual((x, y, units, when), (2000, 2000, 70 * 70, 10))
        self.assertEqual(owner, 12)                 # no se sabe de quien es
        self.assertTrue(web & self.ESTIMATED)
        self.assertFalse(web & self.WEB)

    def test_the_host_may_name_it_first(self):
        g = self.new_game()
        self.blast(g, self.HIDDEN, self.EAST)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(self.found(g)[:4], (2000, 2000, 12, 4900))

    def test_the_smallest_radius_is_the_good_one(self):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN)
        self.blast(g, self.NORTH, self.HIDDEN)
        self.report(g, self.EAST, 900)              # 100 - 30 = 70
        self.report(g, self.NORTH, 2500)            # 110 - 50 = 60
        g.play('alt+x')
        self.assertEqual(self.found(g)[3], 60 * 60)

    # PHost quita minas de todos los solapes a la vez y al mismo ritmo: las que
    # estallan entre dos campos dicen tambien cuando se separaron.

    def test_ours_was_larger_when_they_came_apart(self):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN, 300)
        self.blast(g, self.EAST, (2200, 2000, 90), 800)     # y siguio con otro
        self.report(g, self.EAST, 900)                      # entonces, 1400
        g.play('alt+x')
        self.assertEqual(self.found(g)[3], int((100 - 1400 ** .5) ** 2))

    def test_it_went_on_exploding_against_another_one(self):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN, 300)
        self.blast(g, (1900, 2000, 90), self.HIDDEN, 1000)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(self.found(g)[3], 4900 - 700)

    def test_it_was_destroyed_by_another_one(self):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN, 300)
        self.blast(g, (1900, 2000, 90), self.HIDDEN, 5200)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertIsNone(self.found(g))

    def test_a_real_turn(self):
        """El campo 160 choco con doce en un turno real de PHost 4. Quedandose con
        su informe, sale el radio que el host daba de los demas."""
        g = self.game(race=9)
        g.planet(10, 2000, 2000)
        g.phost()
        hub = (1825, 3059, 160)
        others = {27: (1684, 2894, 201, 6028), 44: (1763, 2928, 199, 29),
                  62: (1825, 3059, 1024, 0), 72: (1712, 3033, 21, 0),
                  109: (1883, 2921, 26, 33), 199: (1830, 2902, 56, 198),
                  213: (1812, 2962, 209, 0), 235: (1720, 2907, 1330, 3513),
                  259: (1864, 2946, 63, 0), 331: (1856, 2873, 802, 3376),
                  397: (1757, 2858, 3696, 9319)}
        for fid, (x, y, units, left) in others.items():
            self.blast(g, hub, (x, y, fid), units)
        self.report(g, hub, 13373, owner=3)
        g.play('alt+x')
        for fid, (x, y, units, left) in others.items():
            with self.subTest(field=fid):
                found = self.found(g, fid)
                self.assertAlmostEqual(found[3] ** .5 if found else 0, left ** .5,
                                       delta=0.15)

    def test_the_old_way_of_exploding_has_no_common_clock(self):
        g = self.new_game()
        g.pconfig = {'AlternativeMinesDestroyMines': 'Yes'}
        self.blast(g, self.EAST, self.HIDDEN, 300)
        self.blast(g, self.EAST, (2200, 2000, 90), 800)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(self.found(g)[3], 4900)

    def test_webs_explode_against_webs(self):
        self.assertTrue(self.found(self.one_blast(web=1))[4] & self.WEB)

    def test_a_field_of_ours_that_is_gone_says_nothing(self):
        g = self.new_game()
        self.report(g, self.EAST, 300)
        self.blast(g, self.EAST, self.HIDDEN, 300)
        g.play('alt+x')
        self.assertIsNone(self.found(g))

    def test_a_field_whose_centre_is_inside_ours_is_gone(self):
        self.assertIsNone(self.found(self.one_blast(units=10100)))

    def test_what_the_host_says_is_better(self):
        g = self.new_game()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        self.report(g, self.HIDDEN, 4500, owner=9)
        g.play('alt+x')
        self.assertEqual(self.found(g)[2:5], (9, 4500, 0))

    def test_a_field_already_on_the_map_keeps_its_owner(self):
        g = self.new_game()
        self.report(g, self.HIDDEN, 8100, owner=9)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(self.found(g)[2:4], (9, 4900))

    def test_a_web_already_on_the_map_is_still_a_web(self):
        """AllowMinesDestroyWebs: un campo normal tambien estalla contra una red."""
        g = self.new_game()
        self.report(g, self.HIDDEN, 8100, owner=7, web=1)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertTrue(self.found(g)[4] & self.WEB)

    def test_another_field_with_the_same_id_does_not(self):
        g = self.new_game()
        self.report(g, (2500, 2500, 84), 8100, owner=9)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(self.found(g)[:4], (2000, 2000, 12, 4900))

    def test_a_field_already_on_the_map_that_is_destroyed(self):
        g = self.new_game()
        self.report(g, self.HIDDEN, 400, owner=9)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 10100)
        g.play('alt+x')
        self.assertEqual(self.found(g)[3], 0)

    def test_reading_the_turn_again_changes_nothing(self):
        for options in ((), ('/M',)):
            with self.subTest(options=options):
                g = self.one_blast()
                before = self.found(g)
                g.play('alt+x', options=options)
                self.assertEqual(self.found(g), before)
                self.assertIsNotNone(before)

    def test_it_stays_until_the_host_reports_it(self):
        g = self.one_blast()
        g.next_turn()
        g.phost()
        g.play('alt+x')
        self.assertEqual(self.found(g)[3::2], (4900, 10))
        g.next_turn()
        g.phost()
        self.report(g, self.HIDDEN, 4000, owner=9)
        g.play('alt+x')
        self.assertEqual(self.found(g)[2:], (9, 4000, 0, 12))

    def kore_game(self, fields):
        """Con KORE.DAT y una nave que barre minas al lado del campo."""
        g = self.new_game()
        g.ship(20, 2000, 2000, mission=2)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        g.kore = fields
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        return g

    def test_kore_without_it_does_not_mean_it_was_swept(self):
        g = self.kore_game({120: (2100, 2000, 30, 3)})
        self.assertEqual(self.found(g)[3], 4900)

    def test_kore_is_better_than_the_estimate(self):
        g = self.kore_game({120: (2100, 2000, 30, 3), 84: (2000, 2000, 65, 9)})
        for again in (False, True):
            with self.subTest(again=again):
                if again:
                    g.play('alt+x')
                x, y, owner, units, web, when = self.found(g)
                self.assertEqual((owner, units), (9, 65 * 65))
                self.assertFalse(web & self.ESTIMATED)

    def outline(self, step, centre, radius):
        """Trazos dibujados sobre esa circunferencia de la pantalla."""
        x, y = centre
        return {l for l in {e[1:5] for e in step if e[0] == 'L'}
                if all(abs(((a - x) ** 2 + (b - y) ** 2) ** .5 - radius) <= 2.5
                       for a, b in (l[:2], l[2:]))}

    def test_it_is_drawn_with_dashes(self):
        """Peticion de Alexander: que no se confunda con los que ensena el host."""
        for keys in (['z'], ['z', 'Tab'], ['z', 'Tab', 'Tab']):
            with self.subTest(zoom=len(keys)):
                self.one_blast(*keys, 'alt+x')
                step = self.steps[len(keys)]
                (x, y, r), = step.circles()         # solo el 120, que si se ve
                radius = r * 70 / 30
                dashes = self.outline(step, (x - r * 100 / 30, y), radius)
                length = sum(((a - c) ** 2 + (b - d) ** 2) ** .5
                             for a, b, c, d in dashes)
                self.assertAlmostEqual(length / (2 * 3.1416 * radius), 0.5, delta=0.12)

    def test_its_screen_says_where_it_comes_from(self):
        self.one_blast('Return', '1')
        texts = self.steps[2].texts()
        self.assertIn('mine field 84', texts)
        self.assertIn('(from explosions)', texts)
        self.assertIn('Radius: 70', texts)
        self.assertFalse([t for t in texts if t.startswith('equal to')])

    def test_its_radius_can_be_changed(self):
        self.one_blast('Return', '1', 'r', 'Escape')
        self.assertIn('(using 100% rate)', self.steps[3].texts())

    def test_it_explains_a_flight_through_mines(self):
        g = self.new_game()
        g.ship(20, 2000, 2000)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        g.ships = []
        g.ship(20, 2000, 2080)
        g.message('(-s0020)<<< SUBSPACE MESSAGE >>>', '', 'SHIP 20',
                  'We have passed through a', 'mine field.',
                  'We passed through  70', 'light years of mines last turn.')
        self.blast(g, self.EAST, self.HIDDEN)
        self.report(g, self.EAST, 900)
        g.play('alt+x')
        self.assertEqual(g.saved_blocks(b'MARK')[11], [])


class HiddenMines(GameTest):
    """"We passed through N light years of mines", de PHost."""
    MINES = 12          # color del tramo entre minas
    TRAIL = 5           # y del resto del trayecto
    PASSAGES = b'MPAS'

    def fly(self, ly, *keys, field=None, dx=60):
        """La nave 20 vuela dx al hacia el este, desde (2000,2000)."""
        g = self.game(race=3)
        g.planet(10, 2000 + dx, 2000)
        g.phost()
        g.ship(20, 2000, 2000)
        g.play('alt+x')
        g.next_turn()
        g.phost()
        g.ships = []
        g.ship(20, 2000 + dx, 2000)
        if ly:
            g.message('(-s0020)<<< SUBSPACE MESSAGE >>>', '', 'SHIP 20',
                      'We have passed through a', 'mine field.',
                      'We passed through  %d' % ly, 'light years of mines last turn.')
        if field:
            x, y, units = field
            g.util_record(0, 7, x, y, 9, units, 0, 0, 0, 2)
        self.steps = g.play('Return', 'Tab', 'Tab', '1', *keys)
        return g

    def spans(self, step, color):
        """Tramos horizontales de ese color, de izquierda a derecha."""
        return sorted((a[0], b[0]) for a, b in self.steps[step].lines(color)
                      if a[1] == b[1] == 240 or a[1] == b[1] == 239)

    def test_the_message_is_read(self):
        g = self.fly(43, 'alt+x')
        self.assertEqual([r[:2] for r in g.saved_blocks(self.PASSAGES)[11]], [[20, 43]])

    def test_the_part_in_mines_starts_where_the_ship_started(self):
        self.fly(20)
        (start, edge), = self.spans(4, self.MINES)
        (edge2, ship), = self.spans(4, self.TRAIL)
        self.assertEqual(edge, edge2)
        self.assertAlmostEqual((edge - start) / (ship - start), 20 / 60, delta=0.03)

    def test_alt_m_counts_from_the_arrival(self):
        self.fly(20, 'alt+m')
        # Alt-M borra lo dibujado (XOR) y dibuja lo nuevo: vale lo ultimo
        last = {e[5]: sorted((e[1], e[3])) for e in self.steps[5] if e[0] == 'L'}
        (start, edge), (edge2, ship) = last[self.TRAIL], last[self.MINES]
        self.assertEqual(edge, edge2)
        self.assertAlmostEqual((edge - start) / (ship - start), 40 / 60, delta=0.03)

    def test_alt_m_is_remembered(self):
        g = self.fly(20, 'alt+m', 'alt+x')
        self.assertEqual(g.saved_blocks(self.PASSAGES)[11][0][3], 1)

    def test_the_whole_flight_in_mines(self):
        for ly in (60, 61):
            with self.subTest(ly=ly):
                self.fly(ly)
                self.assertEqual(len(self.spans(4, self.MINES)), 1)
                self.assertEqual(self.spans(4, self.TRAIL), [])

    def test_without_the_message_the_path_is_as_always(self):
        self.fly(0, 'alt+m')
        for step in (4, 5):
            self.assertEqual(self.spans(step, self.MINES), [])
        self.assertEqual(len(self.spans(4, self.TRAIL)), 1)

    def marks(self, *a, **kw):
        g = self.fly(*a, **kw)
        g.play('alt+x')
        return [r[1:3] for r in g.saved_blocks(b'MARK')[11]]

    def test_ship_is_marked_when_the_field_is_not_on_the_map(self):
        self.assertEqual(self.marks(43), [[2060, 2000]])

    def test_ship_is_not_marked_when_the_field_is_on_the_map(self):
        # radio 30, centro a 13 al de la salida: tapa los 43 primeros
        self.assertEqual(self.marks(43, field=(2013, 2000, 900)), [])

    def test_ship_is_marked_when_the_known_field_explains_only_a_part(self):
        self.assertEqual(self.marks(43, field=(2000, 2000, 100)), [[2060, 2000]])

    def test_reading_the_messages_again_does_not_repeat_the_marks(self):
        g = self.fly(43, 'alt+x')
        for i in range(2):
            g.play('alt+x', options=['/M'])
            self.assertEqual([r[:2] for r in g.saved_blocks(self.PASSAGES)[11]], [[20, 43]])
            self.assertEqual([r[1:3] for r in g.saved_blocks(b'MARK')[11]], [[2060, 2000]])
        self.steps = g.play('Return', 'Tab', 'Tab', '1')
        self.assertEqual(len(self.spans(4, self.MINES)), 1)     # sabe aun de donde venia

    def test_a_field_far_from_the_path_explains_nothing(self):
        self.assertEqual(self.marks(43, field=(2030, 2100, 900)), [[2060, 2000]])


class GatherBuild(GameTest):
    """Misiones extendidas de PHost que cargan minerales del planeta y hacen
    torpedos (24) o cazas (32). El argumento Intercept es el maximo; 0, todos."""

    def orbit(self, planet={}, **ship):
        """Linea F (planeta y sus naves) y municion que tendra la nave."""
        g = self.game(race=9)
        p = dict(T=100, D=50, M=80, supplies=60, funds=200)
        p.update(planet)
        g.planet(10, 2000, 2000, **p)
        g.phost()
        g.ship(20, 2000, 2000, **ship)
        s = g.play('F', 'Return', '1', 'Tab')[4]
        v = dict(f.split(': ') for f in s.text_at(5, 5).split(' | '))
        v['ammo'] = s.text_at(440, 320)     # columna F'cast de la nave
        return v

    def left(self, v, keys):
        return [int(v.get(k, 0)) for k in keys.split()]

    def torps(self, **kw):
        planet = kw.pop('planet', {})
        v = self.orbit(planet, mission=24, tube=1, tubes=2, **kw)
        return self.left(v, 'T D M $ ammo')

    def fighters(self, **kw):
        planet = kw.pop('planet', {})
        v = self.orbit(planet, mission=32, tube=0, bays=3, **kw)
        return self.left(v, 'T M S ammo')

    def test_torpedoes_with_all_there_is(self):
        # el que manda es el duranio: 50
        self.assertEqual(self.torps(), [50, 0, 30, 150, 50])

    def test_torpedoes_up_to_the_maximum(self):
        self.assertEqual(self.torps(intercept=5), [95, 45, 75, 195, 5])

    def test_torpedoes_are_limited_by_the_money_of_the_planet(self):
        # los 500 mc de la nave no cuentan, pero siguen en ella
        self.assertEqual(self.torps(planet={'funds': 7}, credits=500), [93, 43, 73, 500, 7])

    def test_torpedoes_are_limited_by_the_cargo_room(self):
        # caben 200 kt y lleva 190 torpedos
        self.assertEqual(self.torps(torps=190), [90, 40, 70, 190, 200])

    def test_no_torpedoes_without_fuel(self):
        self.assertEqual(self.torps(fuel=0), [100, 50, 80, 200, 0])

    def test_fighters_with_all_there_is(self):
        # 60 suministros dan para 12: 36 T y 24 M
        self.assertEqual(self.fighters(), [64, 56, 0, 12])

    def test_fighters_up_to_the_maximum(self):
        self.assertEqual(self.fighters(intercept=5), [85, 70, 35, 5])

    def test_fighters_also_from_the_minerals_on_board(self):
        # el maximo es de lo que se carga: 5 del planeta y 2 de la bodega
        self.assertEqual(self.fighters(intercept=5, T=6, supplies=10, M=4), [85, 70, 35, 7])

    def test_mission_32_does_not_make_torpedoes(self):
        v = self.orbit(mission=32, tube=1, tubes=2, T=20, D=20, M=20, credits=99)
        self.assertEqual(self.left(v, 'T D M ammo'), [120, 70, 100, 0])

    def burn(self, **ship):
        """Combustible que gastara en volar 80 al, de la ficha de la nave."""
        g = self.game(race=9)
        g.planet(10, 2000, 2000, T=100, D=50, M=80, supplies=60, funds=200)
        g.phost()
        g.ship(20, 2000, 2000, warp=9, wy=80, **ship)
        text = g.play('Return', '1')[2].text_at(496, 152)
        return int(text.split()[1])

    def test_fuel_counts_what_is_made(self):
        tubes, bays = dict(tube=1, tubes=2), dict(tube=0, bays=3)
        self.assertEqual(self.burn(mission=24, **tubes), self.burn(torps=50, **tubes))
        self.assertGreater(self.burn(torps=50, **tubes), self.burn(**tubes))
        self.assertEqual(self.burn(mission=32, **bays), self.burn(torps=12, **bays))
        # carga para 1 y hace 10: quedan 63 T y 42 M
        self.assertEqual(self.burn(mission=32, intercept=1, T=90, M=60, supplies=45, **bays),
                         self.burn(T=63, M=42, torps=10, **bays))

    def test_nothing_from_a_foreign_planet(self):
        self.assertEqual(self.fighters(planet={'owner': 5}), [100, 80, 60, 0])


class Starbases(GameTest):
    """Bases ajenas que dice UTIL.DAT: al visitar un planeta (registro 5) y al
    rendirse una nave (19)."""
    BASE, NO_BASE = 128, 64

    def planet_after(self, *records, before=None):
        """(dueno, actividad y base) del planeta 11, que es ajeno."""
        g = self.game(race=3)
        g.planet(10, 2000, 2000)
        g.xy[11] = (2010, 2000)
        g.phost()
        if before:
            g.util_record(*before)
            g.play('alt+x')
            g.next_turn()
            g.phost()
        for r in records:
            g.util_record(*r)
        g.play('alt+x')
        owner_activity = g.saved_blocks(b'EPLN')[g.turn][11 - 1][1] & 0xFFFF
        return owner_activity & 0xFF, owner_activity >> 8

    def test_visited_planet_with_a_base(self):
        self.assertEqual(self.planet_after((5, 11, 50, 9, 1000, 0, 1)), (9, self.BASE))

    def test_visited_planet_without_a_base(self):
        self.assertEqual(self.planet_after((5, 11, 50, 9, 1000, 0, 0)), (9, self.NO_BASE))

    def test_the_known_activity_is_kept(self):
        # registro 6: actividad 2, que VPA guarda como 3
        self.assertEqual(self.planet_after((5, 11, 50, 9, 1000, 0, 0), before=(6, 11, 9, 2)),
                         (9, self.NO_BASE | 3))

    def test_a_base_that_is_gone_is_forgotten(self):
        visit = (5, 11, 50, 9, 1000, 0)
        self.assertEqual(self.planet_after(visit + (0,), before=visit + (1,)),
                         (9, self.NO_BASE))

    def test_ships_surrender_at_a_base(self):
        self.assertEqual(self.planet_after((19, 20, 3, 11, 9)), (9, self.BASE))

    def test_impossible_surrenders_are_ignored(self):
        self.assertEqual(self.planet_after((19, 20, 3, 0, 9), (19, 20, 3, 501, 9),
                                           (19, 5000, 3, 11, 0), (19, 20, 11, 3)), (0, 0))

    def test_a_surrender_at_our_own_base_changes_nothing(self):
        self.assertEqual(self.planet_after((19, 20, 9, 11, 3)), (0, 0))


class Experience(GameTest):
    """Experiencia que ganara la nave este turno, en su ficha: Ship 20 (L2+47)."""

    def title(self, level=2, planet={}, others=(), race=3, **ship):
        g = self.game(race=race)
        g.pconfig = {'NumExperienceLevels': 4}
        g.pconfig.update(self.pconfig)
        p = dict(supplies=100)
        p.update(planet)
        g.planet(10, 2000, 2000, **p)
        g.phost()
        g.ship(20, 2000, 2000, **ship)
        for sid, x, y, kw in others:
            g.ship(sid, x, y, **kw)
        if level is not None:       # registro 49, puntuacion 1
            g.util_record(49, *[0x2020] * 25, 1, 4, 20, level)
        return g.play('Return', '1')[2].text_at(496, 72)

    def setUp(self):
        self.pconfig = {}

    def gain(self, **kw):
        text = self.title(**kw)
        self.assertRegex(text, r'^Ship 20 \(L2\+\d+\)$')
        return int(text[12:-1])

    def test_games_without_experience_show_nothing(self):
        self.assertEqual(self.title(level=None), 'Ship 20')

    def test_every_turn(self):
        self.assertEqual(self.gain(), 15)

    def test_values_come_from_pconfig(self):
        self.pconfig = {'EPShipAging': 20, 'EPShipMovement100LY': 100}
        self.assertEqual(self.gain(warp=9, wy=80), 20 + 80)

    def test_movement(self):
        self.assertEqual(self.gain(warp=9, wy=80), 15 + 32)

    def test_movement_ends_when_the_fuel_does(self):
        self.assertEqual(self.gain(warp=9, wy=80, fuel=0), 15)

    def test_gravitonic_ships_get_half(self):
        self.assertEqual(self.gain(warp=9, wy=160, hull=44), 15 + 32)

    def test_towed_ships_get_nothing_for_moving(self):
        tower = (21, 2000, 2000, dict(mission=7, tow=20, warp=9, wy=80))
        self.assertEqual(self.gain(warp=9, wy=80, others=[tower]), 15)

    def test_hyperjump(self):
        self.assertEqual(self.gain(warp=9, wy=350, hull=51, fcode=b'HYP'), 15 + 30)

    def test_chunnel(self):
        target = (21, 2000, 2150, dict(hull=56))
        self.assertEqual(self.gain(hull=56, fcode=b'021', others=[target]), 15 + 30)
        near = (21, 2000, 2050, dict(hull=56))
        self.assertEqual(self.gain(hull=56, fcode=b'021', others=[near]), 15)

    def test_alchemy(self):
        self.assertEqual(self.gain(hull=105, supplies=200, T=0), 15 + 3)
        self.assertEqual(self.gain(hull=105, supplies=200, fcode=b'NAL'), 15)

    def test_training(self):
        # casco de 100 tripulantes: 70*25/11, y 70*(25+raiz(8*75))/11
        self.assertEqual(self.gain(mission=38, intercept=25), 15 + 159)
        self.assertEqual(self.gain(mission=38, intercept=100), 15 + 314)
        self.assertEqual(self.gain(mission=38, intercept=500), 15 + 314)
        self.assertEqual(self.gain(mission=38, intercept=25, planet={'owner': 5}), 15)

    def test_training_ships_do_not_move(self):
        self.assertEqual(self.gain(mission=38, intercept=25, warp=9, wy=80), 15 + 159)

    def test_building_torpedoes(self):
        self.pconfig = {'EPShipBuild1000TorpUnits': 500}
        ship = dict(tube=5, tubes=2, T=20, D=20, M=20, credits=500)
        self.assertEqual(self.gain(mission=20, **ship), 15 + 250)
        self.assertEqual(self.gain(fcode=b'mkt', **ship), 15 + 250)
        self.assertEqual(self.gain(**ship), 15)
        self.assertEqual(self.gain(mission=24, tube=5, tubes=2,
                                   planet=dict(T=20, D=20, M=20, funds=500)), 15 + 250)

    def test_building_fighters(self):
        # 10 con lo que lleva; con la mision 32, 5 mas del planeta
        self.pconfig = {'EPShipBuild10Fighters': 10}
        ship = dict(tube=0, bays=2, T=30, M=20, supplies=50)
        planet = dict(T=15, M=10, supplies=25)
        self.assertEqual(self.gain(race=9, mission=9, planet=planet, **ship), 15 + 10)
        self.assertEqual(self.gain(race=9, mission=32, planet=planet, **ship), 15 + 15)
        self.assertEqual(self.gain(race=3, mission=32, planet=planet, **ship), 15)


if __name__ == '__main__':
    unittest.main()
