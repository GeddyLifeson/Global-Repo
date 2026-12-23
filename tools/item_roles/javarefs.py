# javarefs.py: which classes use each registered item. No JDK needed.
# Evidence: another class reads the static field the registry stored the item in, or repeats its full id.
import re, struct
from measure import zips

# classes that list, register, render or generate items without using them
NOT_A_USE = re.compile(r'client|render|model|color|datagen|/data/|provider|tabs?\b|tab\$|creative|regist|/init|setup|'
                       r'mod(items|blocks)|worldgen|world/gen|levelgen|feature|structure|placement|biome|'
                       r'compat|/jei|/emi|/rei/|jade|datafix|remap|alias|/tags?/|itemgroup|'
                       r'types?$|blockentities$|tiles$|definitions|singletons|content$|module$|items$|blocks$|mod$|'
                       r'/all[a-z]+$|advancement|kubejs|shaded|test', re.I)
# operand bytes per opcode; -1 means variable length
SIZES = [0] * 202
for op in (16, 18, 21, 22, 23, 24, 25, 54, 55, 56, 57, 58, 169, 188):
    SIZES[op] = 1
for op in [17, 19, 20, 132, 178, 179, 180, 181, 182, 183, 184, 187, 189, 192, 193, 198, 199] + list(range(153, 169)):
    SIZES[op] = 2
SIZES[197] = 3
for op in (185, 186, 200, 201):
    SIZES[op] = 4


def parse(b):
    """(class name, string constants, [(opcode, value)] of ldc / getstatic / putstatic in code order)."""
    n = struct.unpack_from('>H', b, 8)[0]
    pool, p, i = [None] * n, 10, 1
    while i < n:
        t = b[p]
        p += 1
        if t == 1:
            ln = struct.unpack_from('>H', b, p)[0]
            pool[i] = (t, b[p + 2:p + 2 + ln].decode('utf-8', 'replace'))
            p += 2 + ln
        elif t in (7, 8, 16, 19, 20):
            pool[i] = (t, struct.unpack_from('>H', b, p)[0])
            p += 2
        elif t in (9, 10, 11, 12, 17, 18):
            pool[i] = (t, struct.unpack_from('>HH', b, p))
            p += 4
        elif t in (3, 4):
            p += 4
        elif t in (5, 6):
            p += 8
            i += 1
        elif t == 15:
            p += 3
        else:
            raise ValueError('constant tag %d' % t)
        i += 1
    utf = lambda k: pool[k][1]
    name = utf(pool[struct.unpack_from('>H', b, p + 2)[0]][1])
    p += 6
    p += 2 + 2 * struct.unpack_from('>H', b, p)[0]
    strs = [utf(e[1]) for e in pool if e and e[0] == 8]
    ops = []
    for member in (0, 1):
        count = struct.unpack_from('>H', b, p)[0]
        p += 2
        for _ in range(count):
            attrs = struct.unpack_from('>H', b, p + 6)[0]
            p += 8
            for _ in range(attrs):
                an, ln = struct.unpack_from('>HI', b, p)
                p += 6
                if member and utf(an) == 'Code':
                    size = struct.unpack_from('>I', b, p + 4)[0]
                    walk(b[p + 8:p + 8 + size], pool, ops)
                p += ln
    return name, strs, ops


def walk(code, pool, ops):
    i, end = 0, len(code)
    while i < end:
        op = code[i]
        if op in (18, 19):
            e = pool[code[i + 1] if op == 18 else (code[i + 1] << 8) | code[i + 2]]
            if e and e[0] == 8:
                ops.append((18, pool[e[1]][1]))
        elif op in (178, 179):
            cls, nt = pool[(code[i + 1] << 8) | code[i + 2]][1]
            ops.append((op, (pool[pool[cls][1]][1], pool[pool[nt][1][0]][1])))
        if op == 170:  # tableswitch
            j = (i + 4) & ~3
            lo, hi = struct.unpack_from('>ii', code, j + 4)
            i = j + 12 + 4 * (hi - lo + 1)
        elif op == 171:  # lookupswitch
            j = (i + 4) & ~3
            i = j + 8 + 8 * struct.unpack_from('>i', code, j + 4)[0]
        elif op == 196:  # wide
            i += 6 if code[i + 1] == 132 else 4
        else:
            i += 1 + SIZES[op]


def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def own_class(cls, path):
    """A block or item class reading itself says nothing about a use."""
    simple = norm(re.sub(r'(Block|Item|Entity|BlockEntity|TileEntity|Plant)+$', '', cls.rsplit('/', 1)[-1].split('$')[0]))
    p = norm(path)
    return len(simple) > 3 and (simple in p or p in simple)


def evidence(jars, wanted):
    """wanted: set of item ids. Returns {id: 'jar!class reads Owner.FIELD'}."""
    out = {}
    for path in jars:
        for jar, z in zips(path):
            names = [n for n in z.namelist() if n.endswith('.class')]
            ns_here = {n.split('/')[1] for n in z.namelist() if n.startswith('assets/') and '/items/' in n}
            here = {i for i in wanted if i.split(':')[0] in ns_here}
            if not here or not names:
                continue
            by_path = {}
            for i in here:
                by_path.setdefault(i.split(':', 1)[1], []).append(i)
            fields, reads, texts = {}, [], []
            for n in names:
                try:
                    cls, strs, ops = parse(z.read(n))
                except (ValueError, KeyError, IndexError, struct.error, TypeError):
                    continue
                pend = None
                for op, v in ops:
                    if op == 18 and v in by_path:
                        pend = v
                    elif op == 179 and pend:
                        fields.setdefault((v[0], v[1]), pend)
                        pend = None
                    elif op == 178 and v[0] != cls:
                        reads.append((cls, v))
                if not NOT_A_USE.search(cls):
                    texts += [(cls, s) for s in strs if s in here]
            for cls, key in reads:
                path_ = fields.get(key)
                if not path_:
                    continue
                f, q = norm(key[1]), norm(path_)
                if (q in f or (len(f) > 4 and f in q)) and not NOT_A_USE.search(cls) and not own_class(cls, path_):
                    for i in by_path[path_]:
                        out.setdefault(i, f'{jar}!{cls.replace("/", ".")} reads {key[0].rsplit("/", 1)[-1]}.{key[1]}')
            for cls, s in texts:
                if not own_class(cls, s.split(':', 1)[1]):
                    out.setdefault(s, f'{jar}!{cls.replace("/", ".")} names "{s}"')
    return out
