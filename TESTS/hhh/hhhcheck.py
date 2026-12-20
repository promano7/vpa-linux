#!/usr/bin/env python3
"""Lector de las fuentes de ayuda VHLP (.HHH), con la semantica de
VHLP/VHLPMAKE.PAS, para comprobarlas sin compilar ni dibujar.

- La primera linea es 'VHLP'; las lineas vacias o que empiezan por ';' se
  ignoran. Las lineas acaban en CRLF, LF o CR suelto (hay CR sueltos en
  paginas heredadas de DOS).
- 'PAGE id' abre pagina y pone y=0; 'WIDTH n' cambia el ancho para centrar.
- 'KEY tecla pagina' define una tecla de navegacion.
- 'T/L/F/R/C color x y ...': x '*' = centrado (solo T); y absoluto o '+N',
  relativo al y anterior ('+' = +0, '+-9' = -9). Para L/F/R el segundo
  punto es 'x2 y2' con y2 absoluto o relativo al y del elemento.
- El texto de T es el resto de la linea, recortado por los dos lados.
- Los valores son decimales o '$hex'. Se lee en latin-1 para no tropezar con
  la CP866 de la ayuda rusa (1 byte = 1 caracter, como en la fuente 8x8).
"""
import re
from dataclasses import dataclass, field

WIDTH = 480
CHAR_W = 8
CHAR_H = 8


@dataclass
class Page:
    id: int
    texts: list = field(default_factory=list)   # (x, y, text, lineno)
    lines: list = field(default_factory=list)   # (kind, x, y, x2, y2, lineno)
    keys: dict = field(default_factory=dict)    # tecla -> pagina destino


# Como Trim de Pascal: solo quita caracteres <= ' '. str.strip() de Python
# quitaria tambien \xa0, que en CP866 es la letra 'а'.
_WS = ''.join(chr(c) for c in range(33))


def value(s):
    s = s.strip(_WS)
    neg = s.startswith('-')
    if neg:
        s = s[1:]
    v = int(s[1:], 16) if s.startswith('$') else int(s or '0')
    return -v if neg else v


def _item(rest):
    """Como Parse(s,s1,' ,'#9): primer elemento y el resto."""
    rest = rest.lstrip(' ,\t')
    m = re.match(r'[^ ,\t]*', rest)
    tok = m.group(0)
    return tok, rest[len(tok):]


def _y(tok, cur):
    return cur + value(tok[1:]) if tok.startswith('+') else value(tok)


def parse_hhh(path):
    with open(path, 'rb') as fh:
        data = fh.read().decode('latin-1')
    lines = re.split(r'\r\n|\r|\n', data)
    if lines[0].strip(_WS).upper() != 'VHLP':
        raise ValueError(f'{path}: not a VHLP source')
    pages, page, width, y = {}, None, WIDTH, 0
    for n, raw in enumerate(lines[1:], start=2):
        s = raw.strip(_WS)
        if not s or s.startswith(';'):
            continue
        kw, rest = _item(s)
        kw = kw.upper()
        if kw == 'PAGE':
            tok, _ = _item(rest)
            page = Page(value(tok))
            pages[page.id] = page
            y = 0
            continue
        if kw == 'WIDTH':
            width = value(_item(rest)[0])
            continue
        if page is None:
            raise ValueError(f'{path}:{n}: item before PAGE')
        if kw == 'KEY':
            k, rest = _item(rest)
            t, _ = _item(rest)
            page.keys[value(k)] = value(t)
            continue
        _, rest = _item(rest)                       # color
        xt, rest = _item(rest)
        yt, rest = _item(rest)
        y = _y(yt, y)
        kind = kw[0]
        if kind in 'LFR':
            x2t, rest = _item(rest)
            y2t, rest = _item(rest)
            page.lines.append((kind, value(xt), y, value(x2t), _y(y2t, y), n))
        elif kind == 'C':
            continue
        else:
            text = rest.strip(_WS)
            x = (width - len(text) * CHAR_W) // 2 if xt == '*' else value(xt)
            page.texts.append((x, y, text, n))
    return pages


def overflows(page):
    """Textos o lineas que salen de la ventana de 480x480. La ultima columna
    de cada glifo 8x8 va vacia, asi que un texto puede acabar en x+8*len=481
    sin pintar fuera (caso de la pagina 2)."""
    bad = []
    for x, y, text, n in page.texts:
        if x < 0 or x + CHAR_W * len(text) > WIDTH + 1 or y < 0 or y + CHAR_H > WIDTH:
            bad.append(f'line {n}: x={x} y={y} len={len(text)} {text!r}')
    for kind, x, y, x2, y2, n in page.lines:
        # Una linea por debajo de y=479 cae fuera de la pantalla de 640x480 y
        # no se ve (subrayado de 'See also' de la pagina 4, heredado de DOS);
        # una por la derecha de x=479 pisa el panel derecho.
        if max(x, x2) > WIDTH - 1 or min(x, x2, y, y2) < 0:
            bad.append(f'line {n}: {kind} {x},{y}-{x2},{y2}')
    return bad
