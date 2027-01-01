"""Partida sintetica y ejecucion guiada de VPA, para pruebas de punta a punta.

Game escribe en un directorio una partida minima de VGA Planets, ya
desempaquetada, con los planetas, naves y registros de UTIL.DAT que pida la
prueba. Todos los datos son inventados: no hace falta ninguna partida real ni
RESOURCE.PLN.

Game.play() lanza el VPA compilado con el plugin script_backend (sin servidor
grafico), le pulsa teclas y devuelve lo que ha escrito tras cada una.
"""
import os
import shutil
import struct
import subprocess
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
VPA = os.path.join(ROOT, 'build', 'VPA')
PLUGINS = os.path.join(ROOT, 'build', 'game')

RACES = ['Federation', 'Lizards', 'Birds', 'Fascists', 'Privateers', 'Cyborg',
         'Crystals', 'Empire', 'Robots', 'Rebels', 'Colonies']

PLANET = ('owner', 'id', 'fcode', 'mines', 'factories', 'defense',
          'N', 'T', 'D', 'M', 'colonists', 'supplies', 'funds',
          'Nc', 'Tc', 'Dc', 'Mc', 'Nm', 'Tm', 'Dm', 'Mm', 'Ctax', 'Ntax',
          'Cstat', 'Nstat', 'Ngovt', 'natives', 'Nrace', 'climate', 'build')
PLANET_FMT = '<hh3s3h11l8hh' + 'l' + '3h'
SHIP = ('id', 'owner', 'fcode', 'warp', 'wx', 'wy', 'x', 'y', 'engine', 'hull',
        'beam', 'beams', 'bays', 'tube', 'torps', 'tubes', 'mission', 'enemy',
        'tow', 'damage', 'crew', 'colonists', 'name', 'fuel', 'T', 'D', 'M',
        'supplies')
SHIP_FMT = '<hh3s19h20s5h'
STAMP = ['12-25-202612:00:00', '12-26-202612:00:00', '12-27-202612:00:00']

MOD = {'shift': 1, 'ctrl': 4, 'alt': 8}
KEYS = {'Return': 0x0A, 'Escape': 0x1B, 'Tab': 0x09, 'space': 0x20,
        'Left': 0x25, 'Up': 0x26, 'Right': 0x27, 'Down': 0x28,
        'Insert': 0x9B, 'BackSpace': 0x08}
KEYS.update({'F%d' % n: 0x6F + n for n in range(1, 13)})


def key_line(token):
    """'ctrl+l', 'F6', '1', 'A' o '@x,y' -> linea del guion del plugin."""
    if token.startswith('@'):
        return 'M %s %s' % tuple(token[1:].split(','))
    *mods, name = token.split('+') if len(token) > 1 else [token]
    mask = 0
    for m in mods:
        mask |= MOD[m]
    if name in KEYS:
        return '%d 0 %d' % (KEYS[name], mask)
    if name.isupper():
        mask |= MOD['shift']
    return '%d %d %d' % (ord(name.upper()), ord(name), mask)


class Step(list):
    """Lo que VPA ha dibujado en respuesta a una tecla."""

    def texts(self):
        return [e[4] for e in self if e[0] == 'T']

    def text_at(self, x, y):
        """Ultimo texto escrito en ese punto, o None."""
        found = None
        for e in self:
            if e[0] == 'T' and (e[1], e[2]) == (x, y):
                found = e[4]
        return found

    def lines(self, color):
        """Segmentos de ese color, sin repetir y sin importar el sentido."""
        return {tuple(sorted(((e[1], e[2]), (e[3], e[4]))))
                for e in self if e[0] == 'L' and e[5] == color}

    def circles(self):
        """Circulos continuos: {(x, y, radio)}."""
        return {e[1:4] for e in self if e[0] == 'O'}


class Game:
    def __init__(self, race=4, turn=10):
        self.race, self.turn = race, turn
        self.dir = tempfile.mkdtemp(prefix='vpagame-')
        self.game = os.path.join(self.dir, 'g')
        os.mkdir(self.game)
        self.xy = {}
        self.planets, self.ships, self.util, self.messages = [], [], [], []
        self.kore = None        # campos de KOREn.DAT: {Id: (x, y, radio, dueno)}
        self.pconfig = {}
        self.ini = {'ScreenSaverTime': '0', 'NumericFuelGauge': 'On'}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    # --- contenido de la partida ---

    def planet(self, pid, x, y, **kw):
        self.xy[pid] = (x, y)
        p = dict.fromkeys(PLANET, 0)
        p.update(id=pid, owner=self.race, fcode=b'abc', Cstat=100, climate=50,
                 colonists=100, Nc=1000, Tc=1000, Dc=1000, Mc=1000,
                 Nm=50, Tm=50, Dm=50, Mm=50)
        p.update(kw)
        self.planets.append(p)

    def ship(self, sid, x, y, credits=0, intercept=0, **kw):
        s = dict.fromkeys(SHIP, 0)
        s.update(id=sid, owner=self.race, fcode=b'xyz', x=x, y=y, engine=9,
                 hull=1, beam=1, beams=2, tube=1, crew=100, fuel=100,
                 name=('SHIP %d' % sid).ljust(20).encode())
        s.update(kw)
        s['credits'], s['intercept'] = credits, intercept
        self.ships.append(s)

    def util_record(self, rtype, *words):
        body = struct.pack('<%dh' % len(words), *words)
        self.util.append(struct.pack('<hH', rtype, len(body)) + body)

    def phost(self, version='4.1h'):
        """La partida la lleva PHost: VPA lo sabe por este mensaje."""
        self.messages.append(['(-h0000)PHOST v%s' % version])

    # --- ficheros ---

    def _put(self, name, data, where=None):
        with open(os.path.join(where or self.game, name), 'wb') as f:
            f.write(data)

    def write(self):
        put, r = self._put, self.race
        put('PLANET.NM', b''.join(b'%-20s' % (b'Planet %d' % i) for i in range(1, 501)))
        put('STORM.NM', b''.join(b'%-20s' % (b'Storm %d' % i) for i in range(1, 51)))
        put('RACE.NM', b''.join(b'%-30s' % n.encode() for n in RACES)
            + b''.join(b'%-20s' % n.encode() for n in RACES)
            + b''.join(b'%-12s' % n.encode() for n in RACES))
        put('BEAMSPEC.DAT', b''.join(
            struct.pack('<20s8h', b'%-20s' % (b'Beam %d' % i), i, 1, 1, 1, 1, i, 10, 10)
            for i in range(1, 11)))
        put('TORPSPEC.DAT', b''.join(
            struct.pack('<20s9h', b'%-20s' % (b'Torp %d' % i), i, i, 1, 1, 1, 1, i, 10, 10)
            for i in range(1, 11)))
        put('ENGSPEC.DAT', b''.join(
            struct.pack('<20s5h9l', b'%-20s' % (b'Engine %d' % i), i, 1, 1, 1, i,
                        *[100 * w * w for w in range(1, 10)])
            for i in range(1, 10)))
        put('HULLSPEC.DAT', b''.join(
            struct.pack('<30s15h', b'%-30s' % (b'HULL %d' % i), 1, 0, 10, 10, 10,
                        200, 100, 2, 100, 1, 200, 0, 2, 4, 50)
            for i in range(1, 106)))
        put('TRUEHULL.DAT', struct.pack('<220h', *[(i % 20) + 1 for i in range(220)]))
        put('XYPLAN.DAT', b''.join(
            struct.pack('<3h', *self.xy.get(i, (0, 0)), 0) for i in range(1, 501)))

        stamp = STAMP[self.turn % 3].encode()
        password = bytes(c - 32 for c in b'NOPASSWORD') + bytes(10)
        gen = stamp + bytes(88) + struct.pack('<h', r) + password + bytes(1) \
            + bytes(12) + bytes(12) + struct.pack('<h', self.turn) + bytes(2)
        assert len(gen) == 0x9D
        put('GEN%d.DAT' % r, gen)

        pdata = struct.pack('<h', len(self.planets)) + b''.join(
            struct.pack(PLANET_FMT, *[p[k] for k in PLANET[:20]],
                        *[p[k] for k in PLANET[20:]]) for p in self.planets)
        ships = struct.pack('<h', len(self.ships)) + b''.join(
            struct.pack(SHIP_FMT, *[s[k] for k in SHIP]) + bytes(28)
            + struct.pack('<2h', s['intercept'], s['credits']) for s in self.ships)
        empty = struct.pack('<h', 0) + bytes(10)
        for ext in ('DAT', 'DIS'):
            put('PDATA%d.%s' % (r, ext), pdata + bytes(10))
            put('SHIP%d.%s' % (r, ext), ships + bytes(10))
            put('BDATA%d.%s' % (r, ext), empty)
        put('TARGET%d.DAT' % r, empty)
        put('SHIPXY%d.DAT' % r, bytes(8 * 999 + 10))
        put('MESS%d.DAT' % r, empty)
        put('VCR%d.DAT' % r, empty)
        head = 2 + 6 * len(self.messages)
        idx, body = b'', b''
        for lines in self.messages:
            raw = ''.join(l.ljust(40)[:40] for l in lines).encode('latin1')
            idx += struct.pack('<lh', head + len(body) + 1, len(raw))
            body += bytes(c + 13 for c in raw)
        put('MDATA%d.DAT' % r, struct.pack('<h', len(self.messages)) + idx + body)
        kore = os.path.join(self.game, 'KORE%d.DAT' % r)
        if self.kore is not None:
            field = b''.join(struct.pack('<4h', *self.kore.get(i, (0, 0, 0, 0)))
                             for i in range(1, 501))
            put('KORE%d.DAT' % r, (struct.pack('<h', self.turn).ljust(0x66, b'\0')
                                   + field).ljust(0x3200, b'\0'))
        elif os.path.exists(kore):
            os.remove(kore)
        util = os.path.join(self.game, 'UTIL%d.DAT' % r)
        if self.util:
            put('UTIL%d.DAT' % r, b''.join(self.util))
        elif os.path.exists(util):
            os.remove(util)

        # Lo que VPA busca en el directorio desde el que se lanza
        for name in ('VPA.HLP', 'VPA.MSG', 'DISTTABL.DAT', 'LITT_VPA.CHR'):
            shutil.copy(os.path.join(ROOT, name), self.dir)
        put('RESOURCE.PLN', bytes(700000), self.dir)
        if self.pconfig:
            put('PCONFIG.SRC', ('% phost\n' + ''.join(
                '%s = %s\n' % kv for kv in self.pconfig.items())).encode())
        put('VPA.INI', ''.join('%s = %s\n' % kv for kv in self.ini.items()).encode(),
            self.dir)

    def next_turn(self):
        self.turn += 1
        self.util, self.messages = [], []
        self.kore = None

    # --- ejecucion ---

    @staticmethod
    def _read(name):
        if not os.path.exists(name):
            return ''
        with open(name, encoding='latin1') as f:
            return f.read()

    def play(self, *keys, timeout=30, options=()):
        """Escribe la partida, pulsa las teclas y devuelve un Step por tecla
        (el primero, el 0, es el arranque)."""
        self.write()
        script = os.path.join(self.dir, 'script')
        log = os.path.join(self.dir, 'log')
        with open(script, 'w') as f:
            f.write(''.join(key_line(k) + '\n' for k in keys))
        env = dict(os.environ, VPA_GRAPH_BACKEND='x11', VPA_GRAPH_PLUGIN_DIR=PLUGINS,
                   VPA_SCRIPT=script, VPA_SCRIPT_LOG=log)
        if os.path.exists(log):
            os.remove(log)
        with open(os.path.join(self.dir, 'stdout'), 'w+') as out:
            p = subprocess.Popen([VPA, str(self.race), 'g', *options], cwd=self.dir, env=env,
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=out)
            end = time.time() + timeout
            done = False
            while p.poll() is None and not done and time.time() < end:
                time.sleep(0.02)
                done = self._read(log).endswith('E\n')
            exited = p.poll() is not None
            if not exited:
                p.kill()
                p.wait()
            out.seek(0)
            self.stdout = out.read()
        steps = [Step()]
        for line in self._read(log).split('\n')[:-1]:
            kind, _, rest = line.partition(' ')
            if kind == 'K':
                steps.append(Step())
            elif kind == 'T':
                x, y, c, t = rest.split(' ', 3)
                steps[-1].append(('T', int(x), int(y), int(c), t))
            elif kind in 'LO':
                steps[-1].append((kind, *map(int, rest.split())))
        self.exited = exited
        if len(steps) != len(keys) + 1 or not (done or exited):
            raise AssertionError('VPA no llego al final del guion:\n' + self.stdout)
        return steps

    def saved_storms(self):
        """{turno: {id: tormenta}} de los turnos guardados en VPAn.DB."""
        with open(os.path.join(self.game, 'VPA%d.DB' % self.race), 'rb') as f:
            data = f.read()
        turns, pos, turn = {}, 15, None
        while pos + 10 <= len(data):
            tag, size, number = struct.unpack_from('<4slh', data, pos)
            pos += 10
            if tag == b'TURN':          # su tamano es el de todos sus bloques
                turn = turns.setdefault(number, {})
                size = 18 + 88          # fecha y puntuaciones
            elif tag == b'IONS':
                for i in range(number):
                    v = struct.unpack_from('<h5hB?4h', data, pos + i * 22)
                    turn[v[0]] = dict(zip(('x', 'y', 'radius', 'voltage', 'heading',
                                           'warp', 'grow', 'px1', 'py1', 'px2', 'py2'),
                                          v[1:]))
            pos += size
        return turns

    def message(self, *lines):
        """Mensaje recibido, con sus lineas separadas como las manda PHost."""
        text = '\r'.join(lines)
        self.messages.append([text[i:i + 40] for i in range(0, len(text), 40)])

    def saved_blocks(self, tag):
        """{turno: [registro, ...]} de los bloques de ese tipo de VPAn.DB, con
        cada registro como una lista de enteros de 16 bits."""
        with open(os.path.join(self.game, 'VPA%d.DB' % self.race), 'rb') as f:
            data = f.read()
        turns, pos, turn = {}, 15, None
        while pos + 10 <= len(data):
            t, size, number = struct.unpack_from('<4slh', data, pos)
            pos += 10
            if t == b'TURN':
                turn, size = number, 18 + 88
                turns[turn] = []
            elif t == tag and number:
                step = size // number
                turns[turn] = [list(struct.unpack_from('<%dh' % (step // 2), data,
                                                       pos + i * step))
                               for i in range(number)]
            pos += size
        return turns

    def saved_mines(self):
        """{turno: Ids de los campos de minas guardados}."""
        return {t: [r[0] for r in v] for t, v in self.saved_blocks(b'MINE').items()}

    def saved_natives(self):
        """{planeta: (raza nativa, clanes, clima)} del ultimo turno guardado;
        -1 es que no se sabe."""
        with open(os.path.join(self.game, 'VPA%d.DB' % self.race), 'rb') as f:
            data = f.read()
        pos = data.rindex(b'PLAN')
        size, number = struct.unpack_from('<lh', data, pos + 4)
        found = {}
        for i in range(number):
            r = data[pos + 10 + i * (size // number):][:size // number]
            natives, nrace, climate = struct.unpack('<lhh', r[-10:-2])
            found[struct.unpack_from('<h', r)[0]] = (nrace, natives, climate)
        return found
