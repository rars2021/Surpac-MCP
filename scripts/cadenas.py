"""Extrae cadenas ASCII y UTF-16LE de un binario (sustituto de `strings`).

Uso:  python scripts\\cadenas.py <archivo> [regex] [-n 5]
"""
import re
import sys


def cadenas(path, n=5):
    d = open(path, 'rb').read()
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % n, d):
        yield m.start(), m.group().decode('ascii')
    for m in re.finditer(rb'(?:[\x20-\x7e]\x00){%d,}' % n, d):
        yield m.start(), m.group().decode('utf-16le')


if __name__ == '__main__':
    args = sys.argv[1:]
    n = 5
    if '-n' in args:
        i = args.index('-n')
        n = int(args[i + 1])
        del args[i:i + 2]
    pat = re.compile(args[1], re.I) if len(args) > 1 else None
    vistos = set()
    for off, s in cadenas(args[0], n):
        if (pat is None or pat.search(s)) and s not in vistos:
            vistos.add(s)
            print('%08x  %s' % (off, s))
