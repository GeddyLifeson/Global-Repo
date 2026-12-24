# nbt.py: read and write structure files, keeping every tag's type, and put loot chests in them.
import gzip, io, struct

FMT = {1: '>b', 2: '>h', 3: '>i', 4: '>q', 5: '>f', 6: '>d'}


def load(raw):
    """(tag, value) of the root compound. A compound is {name: (tag, value)}, a list is (item tag, [values])."""
    f = io.BytesIO(gzip.decompress(raw))
    num = lambda fmt: struct.unpack(fmt, f.read(struct.calcsize(fmt)))[0]
    text = lambda: f.read(num('>H')).decode('utf-8')

    def value(t):
        if t in FMT:
            return num(FMT[t])
        if t == 7:
            return f.read(num('>i'))
        if t == 8:
            return text()
        if t == 9:
            of = num('>b')
            return of, [value(of) for _ in range(num('>i'))]
        if t == 10:
            out = {}
            while True:
                k = num('>b')
                if not k:
                    return out
                name = text()
                out[name] = k, value(k)
        return [num('>i' if t == 11 else '>q') for _ in range(num('>i'))]

    t = num('>b')
    text()
    return t, value(t)


def dump(root):
    f = io.BytesIO()
    num = lambda fmt, v: f.write(struct.pack(fmt, v))

    def text(s):
        b = s.encode('utf-8')
        num('>H', len(b))
        f.write(b)

    def value(t, v):
        if t in FMT:
            num(FMT[t], v)
        elif t == 7:
            num('>i', len(v))
            f.write(v)
        elif t == 8:
            text(v)
        elif t == 9:
            num('>b', v[0])
            num('>i', len(v[1]))
            for x in v[1]:
                value(v[0], x)
        elif t == 10:
            for name, (k, x) in v.items():
                num('>b', k)
                text(name)
                value(k, x)
            num('>b', 0)
        else:
            num('>i', len(v))
            for x in v:
                num('>i' if t == 11 else '>q', x)

    num('>b', root[0])
    text('')
    value(*root)
    return gzip.compress(f.getvalue(), mtime=0)


def add_chests(raw, tables):
    """One minecraft:chest per loot table, in the lowest open spots nearest the middle that have a floor."""
    tag, top = load(raw)
    size = top['size'][1][1]
    palette = top['palette'][1][1]
    blocks = top['blocks'][1][1]
    at = {tuple(b['pos'][1][1]): b for b in blocks}
    air = {i for i, p in enumerate(palette) if p['Name'][1] == 'minecraft:air'}
    solid = lambda p: p in at and at[p]['state'][1] not in air
    spots = sorted((p for p, b in at.items() if b['state'][1] in air and solid((p[0], p[1] - 1, p[2]))),
                   key=lambda p: (p[1], abs(p[0] - size[0] // 2) + abs(p[2] - size[2] // 2), p))
    assert len(spots) >= len(tables), f'only {len(spots)} free floor spots for {len(tables)} chests'
    palette.append({'Name': (8, 'minecraft:chest')})
    for pos, table in zip(spots, tables):
        at[pos]['state'] = 3, len(palette) - 1
        at[pos]['nbt'] = 10, {'id': (8, 'minecraft:chest'), 'LootTable': (8, table)}
    return dump((tag, top))


if __name__ == '__main__':
    # round trip: what is written reads back the same
    sample = 10, {'size': (9, (3, [3, 3, 3])), 'palette': (9, (10, [{'Name': (8, 'minecraft:stone')}, {'Name': (8, 'minecraft:air')}])),
                  'blocks': (9, (10, [{'pos': (9, (3, [1, 0, 1])), 'state': (3, 0)}, {'pos': (9, (3, [1, 1, 1])), 'state': (3, 1)}]))}
    assert load(dump(sample)) == sample
    got = load(add_chests(dump(sample), ['a:b']))[1]
    assert got['blocks'][1][1][1]['nbt'][1]['LootTable'] == (8, 'a:b')
    print('ok')
