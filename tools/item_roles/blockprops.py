# blockprops.py: read from class files which registered blocks need the right tool to drop. No JDK needed.
# A static reading, not a run of the game: names built at run time stay unresolved.
import io, re, struct, zipfile
from javarefs import SIZES

LOADS = (18, 19)
INVOKES = (182, 183, 184, 185, 186)


class Class:
    def __init__(self, raw):
        n = struct.unpack_from('>H', raw, 8)[0]
        pool, p, i = [None] * n, 10, 1
        while i < n:
            t = raw[p]
            p += 1
            if t == 1:
                ln = struct.unpack_from('>H', raw, p)[0]
                pool[i] = (t, raw[p + 2:p + 2 + ln].decode('utf-8', 'replace'))
                p += 2 + ln
            elif t in (7, 8, 16, 19, 20):
                pool[i] = (t, struct.unpack_from('>H', raw, p)[0])
                p += 2
            elif t in (9, 10, 11, 12, 17, 18):
                pool[i] = (t, struct.unpack_from('>HH', raw, p))
                p += 4
            elif t in (3, 4):
                p += 4
            elif t in (5, 6):
                p += 8
                i += 1
            elif t == 15:
                pool[i] = (t, struct.unpack_from('>BH', raw, p))
                p += 3
            i += 1
        self.pool = pool
        utf = lambda k: pool[k][1]
        cls = lambda k: utf(pool[k][1])
        this, sup = struct.unpack_from('>HH', raw, p + 2)
        self.name, self.super = cls(this), cls(sup) if sup else None
        p += 6
        p += 2 + 2 * struct.unpack_from('>H', raw, p)[0]
        codes, self.bootstrap = [], []
        for member in ('field', 'method', 'class'):
            count = 1 if member == 'class' else struct.unpack_from('>H', raw, p)[0]
            p += 0 if member == 'class' else 2
            for _ in range(count):
                if member != 'class':
                    name, desc = struct.unpack_from('>HH', raw, p + 2)
                    p += 6
                attrs = struct.unpack_from('>H', raw, p)[0]
                p += 2
                for _ in range(attrs):
                    an, ln = struct.unpack_from('>HI', raw, p)
                    p += 6
                    if member == 'method' and utf(an) == 'Code':
                        size = struct.unpack_from('>I', raw, p + 4)[0]
                        codes.append((utf(name), utf(desc), raw[p + 8:p + 8 + size]))
                    elif member == 'class' and utf(an) == 'BootstrapMethods':
                        q = p + 2
                        for _ in range(struct.unpack_from('>H', raw, p)[0]):
                            _, argc = struct.unpack_from('>HH', raw, q)
                            self.bootstrap.append(struct.unpack_from('>%dH' % argc, raw, q + 4))
                            q += 4 + 2 * argc
                    p += ln
        self.methods = {(n, d): self.decode(c) for n, d, c in codes}

    def ref(self, k):
        c, nt = self.pool[k][1]
        name, desc = self.pool[nt][1]
        return self.pool[self.pool[c][1]][1], self.pool[name][1], self.pool[desc][1]

    def decode(self, code):
        """[(opcode, value)] for constants, field access, new and calls; a lambda becomes a call to its body."""
        ops, i = [], 0
        while i < len(code):
            op = code[i]
            k = (code[i + 1] << 8) | code[i + 2] if i + 2 < len(code) else 0
            if op in LOADS:
                e = self.pool[code[i + 1] if op == 18 else k]
                if e and e[0] == 8:
                    ops.append((18, self.pool[e[1]][1]))
            elif op in (178, 179, 182, 183, 184, 185):
                ops.append((op, self.ref(k)))
            elif op == 187:
                ops.append((op, self.pool[self.pool[k][1]][1]))
            elif op == 186:
                bsm, nt = self.pool[k][1]
                for arg in self.bootstrap[bsm]:
                    e = self.pool[arg]
                    if e and e[0] == 15:
                        target = self.ref(e[1][1])
                        ops.append((183 if e[1][0] == 8 else 186, target))
                        if e[1][0] == 8:
                            ops.append((187, target[0]))
                    elif e and e[0] == 8:
                        ops.append((18, self.pool[e[1]][1]))
            if op == 170:
                j = (i + 4) & ~3
                lo, hi = struct.unpack_from('>ii', code, j + 4)
                i = j + 12 + 4 * (hi - lo + 1)
            elif op == 171:
                j = (i + 4) & ~3
                i = j + 8 + 8 * struct.unpack_from('>i', code, j + 4)[0]
            elif op == 196:
                i += 6 if code[i + 1] == 132 else 4
            else:
                i += 1 + SIZES[op]
        return ops


class Index:
    """Every class of a set of jars, and which of their methods and static fields end up asking for the right tool."""

    def __init__(self, paths, vanilla=None):
        self.classes = {}
        self.memo = {}
        self.fields = {}
        self.vanilla = vanilla or {}
        stack = [zipfile.ZipFile(p) for p in paths]
        while stack:
            z = stack.pop()
            for n in z.namelist():
                if n.endswith('.jar') and n.startswith('META-INF/'):
                    stack.append(zipfile.ZipFile(io.BytesIO(z.read(n))))
                elif n.endswith('.class'):
                    self.add(z.read(n))

    def add(self, raw):
        try:
            c = Class(raw)
        except (ValueError, KeyError, IndexError, struct.error, TypeError):
            return
        self.classes[c.name] = c

    def find(self, owner, name, desc):
        while owner in self.classes:
            c = self.classes[owner]
            if (name, desc) in c.methods:
                return c, c.methods[name, desc]
            owner = c.super
        return None

    def marks(self, ops, depth=0):
        """What a run of instructions asks for: a set out of {'tool', 'noloot'}."""
        out = set()
        for i, (op, v) in enumerate(ops):
            if op == 18:
                continue
            if op == 187:
                c = self.classes.get(v)
                for (n, d) in c.methods if c else ():
                    if n == '<init>':
                        out |= self.method(v, n, d, depth)
            elif op == 178:
                if v[0] == 'net/minecraft/world/level/block/Blocks':
                    following = [x[1][1] for x in ops[i + 1:i + 3] if x[0] in INVOKES]
                    # copied properties, a stair or wall built from the block, or a supplier that only names it
                    if len(ops) == 1 or any(re.search(r'copy|stair|wall', f, re.I) for f in following):
                        out |= self.vanilla.get(v[1], set())
                else:
                    out |= self.field(v[0], v[1], depth)
            elif op in INVOKES:
                if v[1] == 'requiresCorrectToolForDrops':
                    out.add('tool')
                elif v[1] in ('noLootTable', 'noDrops'):
                    out.add('noloot')
                else:
                    out |= self.method(*v, depth=depth)
        return out

    def method(self, owner, name, desc, depth=0):
        key = owner, name, desc
        if key not in self.memo:
            self.memo[key] = set()
            hit = self.find(owner, name, desc)
            if hit and depth < 8:
                # a method that registers several things is not one block's properties
                if sum(1 for op, v in hit[1] if op == 179) <= 1:
                    self.memo[key] = self.marks(hit[1], depth + 1)
        return self.memo[key]

    def field(self, owner, name, depth=0):
        """Marks of the code that filled a static field."""
        if owner not in self.fields:
            self.fields[owner] = {}
            c = self.classes.get(owner)
            for (n, d), ops in (c.methods.items() if c else ()):
                if n == '<clinit>':
                    start = 0
                    for i, (op, v) in enumerate(ops):
                        if op == 179 and v[0] == owner:
                            self.fields[owner][v[1]] = ops[start:i]
                            start = i + 1
        key = owner, name, None
        if key not in self.memo:
            self.memo[key] = set()
            if depth < 8 and name in self.fields[owner]:
                self.memo[key] = self.marks(self.fields[owner][name], depth + 1)
        return self.memo[key]

    def registrations(self, wanted):
        """{(block path, class): marks}, from each place that names it. A registration runs to the field store that
        keeps the block; a run holding several names is cut at each registry call."""
        found = {}
        for c in list(self.classes.values()):
            for ops in c.methods.values():
                start = 0
                for i, (op, v) in enumerate(ops):
                    if op != 179 and i != len(ops) - 1:
                        continue
                    chunk, start = ops[start:i + 1], i + 1
                    named = [(k, x[1].split(':')[-1]) for k, x in enumerate(chunk)
                             if x[0] == 18 and x[1].split(':')[-1] in wanted]
                    if len({n for _, n in named}) == 1:
                        found.setdefault((named[0][1], c.name), set()).update(self.marks(chunk))
                        continue
                    cut, names = 0, []
                    for k, (o, x) in enumerate(chunk):
                        if o == 18 and x.split(':')[-1] in wanted:
                            names.append(x.split(':')[-1])
                        if names and (o in INVOKES and re.search(r'register|block', x[1], re.I) or k == len(chunk) - 1):
                            m = self.marks(chunk[cut:k + 1])
                            for n in names:
                                found.setdefault((n, c.name), set()).update(m)
                            names, cut = [], k + 1
        return found


def vanilla_blocks(jar):
    """Blocks field name -> marks, so that copying a vanilla block's properties carries them over."""
    ix = Index([])
    with zipfile.ZipFile(jar) as z:
        for n in ('net/minecraft/world/level/block/Blocks.class',):
            ix.add(z.read(n))
    owner = 'net/minecraft/world/level/block/Blocks'
    ix.field(owner, 'STONE')
    out = {}
    for _ in range(3):  # copies of copies
        ix.vanilla, ix.memo = out, {}
        out = {name: ix.field(owner, name) for name in ix.fields[owner]}
    return out


if __name__ == '__main__':
    import json, sys
    v = vanilla_blocks(json.load(open(sys.argv[1]))['jars']['vanilla'])
    needs = {k for k, m in v.items() if 'tool' in m}
    for k in ('STONE', 'COBBLESTONE', 'IRON_BLOCK', 'IRON_ORE', 'OBSIDIAN', 'STONE_BRICKS', 'DEEPSLATE', 'NETHER_BRICKS'):
        assert k in needs, k
    for k in ('OAK_PLANKS', 'DIRT', 'GLASS', 'OAK_LOG', 'SAND', 'OAK_LEAVES'):
        assert k not in needs, k
    print('ok: vanilla blocks', len(v), 'need a tool', len(needs))
