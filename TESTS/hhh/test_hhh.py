#!/usr/bin/env python3
"""Pruebas estaticas de las fuentes de la ayuda (VHLP/VPA.HHH y VPA_RUS.HHH).

Comprueban, sin graficos, que ningun texto se sale de la ventana de ayuda de
480x480, que toda tecla KEY lleva a una pagina que existe y que la navegacion
de las paginas de friendly codes (17, 18, 19) es la acordada.
Se ejecuta con `make hhh-check`.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hhhcheck import parse_hhh, overflows  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FILES = [os.path.join(ROOT, 'VHLP', n) for n in ('VPA.HHH', 'VPA_RUS.HHH')]

F1, F12, SPACE = 0x3B00, 0x8600, 32


class HelpSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {f: parse_hhh(f) for f in FILES}

    def test_no_overflow(self):
        for f, pages in self.pages.items():
            for page in pages.values():
                with self.subTest(file=os.path.basename(f), page=page.id):
                    self.assertEqual(overflows(page), [])

    def test_key_targets_exist(self):
        for f, pages in self.pages.items():
            for page in pages.values():
                for key, target in page.keys.items():
                    with self.subTest(file=os.path.basename(f), page=page.id, key=hex(key)):
                        self.assertTrue(target in pages, f'KEY {key:#x} -> {target} missing')

    def test_fcodes_cycle(self):
        for f, pages in self.pages.items():
            for pid, nxt in ((17, 18), (18, 19), (19, 17)):
                with self.subTest(file=os.path.basename(f), page=pid):
                    self.assertTrue(pid in pages, f'page {pid} missing')
                    keys = pages[pid].keys
                    self.assertEqual(keys.get(F12), nxt)
                    self.assertEqual(keys.get(SPACE), 0)
                    self.assertEqual(keys.get(F1), 10)

    def test_general_help_f12(self):
        for f, pages in self.pages.items():
            for pid in (0, 10):
                with self.subTest(file=os.path.basename(f), page=pid):
                    self.assertEqual(pages[pid].keys.get(F12), 17)


    def test_fcodes_review_facts(self):
        """Datos que la revision final encontro mal o incompletos."""
        want = {
            'VPA.HHH': {
                19: ['Super Star Destroyer', 'cancels the ship', '(mfX does)', 'Super Spy',
                     'nearest', 'Force a Surrender'],
                18: ['warp > 0', 'x23 = 23', '-99..-1', 'ATT/NUK', 'locking alliance',
                     'any of your ships', 'turns WRS'],
                17: ['your race cannot build'],
            },
            'VPA_RUS.HHH': {
                19: ['Super Star Destroyer', 'отменяет', '(кроме mfX)', 'Super Spy',
                     'ближайшей', 'Force a Surrender', 'Служебные коды'],
                18: ['варп > 0', 'x23 = 23', 'Refinery', '-99..-1', 'ATT/NUK',
                     'любого вашего', 'меняется на WRS'],
                17: ['раса не строит', 'Служебные коды'],
            },
        }
        for f, pages in self.pages.items():
            name = os.path.basename(f)
            enc = 'cp866' if 'RUS' in name else 'ascii'
            for pid, phrases in want[name].items():
                text = '\n'.join(t for _, _, t, _ in pages[pid].texts)
                text = text.encode('latin-1').decode(enc)
                for ph in phrases:
                    with self.subTest(file=name, page=pid, phrase=ph):
                        self.assertIn(ph, text)


if __name__ == '__main__':
    unittest.main()
