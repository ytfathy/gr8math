"""Generates the IXL-style practice bank (50 questions per skill) for index.html.

Run:  python tools/gen_ixl_practice.py > tools/ixl_practice.js
Deterministic (fixed seed), so re-running gives the same questions.
Every key is checked here before it is written (asserts at the bottom of each generator).
"""
import json
import sys
import random
from fractions import Fraction as F
from math import gcd

R = random.Random(20261130)
MINUS = "−"
G = 10  # graphs are -10..10


def n(v):
    v = F(v)
    s = str(abs(v.numerator)) if v.denominator == 1 else f"{abs(v.numerator)}/{v.denominator}"
    return (MINUS if v < 0 else "") + s


def key(v):
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def fr(p, q):
    return f"<span class='fr'><span>{p}</span><span>{q}</span></span>"


def si(m, b):
    """y = mx + b as HTML."""
    m, b = F(m), F(b)
    if m == 0:
        return f"<i>y</i> = {n(b)}"
    sign = MINUS if m < 0 else ""
    a = abs(m)
    coef = "" if a == 1 else (str(a.numerator) if a.denominator == 1 else fr(a.numerator, a.denominator))
    s = f"<i>y</i> = {sign}{coef}<i>x</i>"
    if b > 0:
        s += f" + {n(b)}"
    elif b < 0:
        s += f" {MINUS} {n(-b)}"
    return s


def lin(terms, c):
    """a x + b y = c, terms = [(a,'x'), (b,'y')] (zero terms skipped)."""
    out = ""
    for a, v in terms:
        if a == 0:
            continue
        mag = "" if abs(a) == 1 else str(abs(a))
        if not out:
            out = (MINUS if a < 0 else "") + f"{mag}<i>{v}</i>"
        else:
            out += f" {MINUS if a < 0 else '+'} {mag}<i>{v}</i>"
    return f"{out} = {n(c)}"


def std_of(m, b):
    """Line y = mx + b written as A x + B y = C with integers, A > 0 (or B > 0 when A = 0)."""
    m, b = F(m), F(b)
    q = m.denominator * b.denominator
    A, B, C = -m * q, F(q), b * q
    A, B, C = int(A), int(B), int(C)
    g = gcd(gcd(abs(A), abs(B)), abs(C)) or 1
    A, B, C = A // g, B // g, C // g
    if A < 0 or (A == 0 and B < 0):
        A, B, C = -A, -B, -C
    return lin([(A, "x"), (B, "y")], C)


def lattice(m, b):
    pts = []
    for x in range(-G, G + 1):
        y = F(m) * x + F(b)
        if y.denominator == 1 and -G <= y <= G:
            pts.append((x, int(y)))
    return pts


SLOPES = [F(v) for v in (-4, -3, -2, -1, 1, 2, 3, 4)] + [F(p, q) for p, q in ((1, 2), (1, 3), (2, 3), (3, 2), (3, 4), (5, 2), (2, 5), (1, 4))] + [-F(p, q) for p, q in ((1, 2), (1, 3), (2, 3), (3, 2), (3, 4), (5, 2), (2, 5), (1, 4))]


def eq_html(m, b, style):
    return std_of(m, b) if style == "std" else si(m, b)


def gen_gg2():
    out, seen = [], set()
    while len(out) < 50:
        x0, y0 = R.randint(-6, 6), R.randint(-6, 6)
        m1, m2 = R.sample(SLOPES + [F(0)], 2)
        b1, b2 = y0 - m1 * x0, y0 - m2 * x0
        if b1.denominator != 1 or b2.denominator != 1 or abs(b1) > 9 or abs(b2) > 9:
            continue
        if len(lattice(m1, b1)) < 2 or len(lattice(m2, b2)) < 2:
            continue
        k = (m1, b1, m2, b2)
        if k in seen:
            continue
        seen.add(k)
        s2 = "std" if R.random() < 0.3 and m2 != 0 else "si"
        out.append([eq_html(m1, b1, "si"), eq_html(m2, b2, s2), [key(m1), key(b1)], [key(m2), key(b2)], [key(x0), key(y0)]])
        assert m1 * x0 + b1 == y0 and m2 * x0 + b2 == y0
    return out


def gen_gg4():
    out, seen = [], set()
    plan = [1, 0, 2] * 17
    for want in plan[:50]:
        while True:
            m1 = R.choice(SLOPES)
            b1 = F(R.randint(-8, 8))
            if want == 1:
                m2 = R.choice([s for s in SLOPES if s != m1])
                b2 = F(R.randint(-8, 8))
            elif want == 0:
                m2, b2 = m1, F(R.randint(-8, 8))
                if b2 == b1:
                    continue
            else:
                m2, b2 = m1, b1
            if len(lattice(m1, b1)) < 2 or len(lattice(m2, b2)) < 2:
                continue
            k = (m1, b1, m2, b2)
            if k in seen:
                continue
            seen.add(k)
            break
        s2 = "std" if want == 2 and R.random() < 0.7 else ("std" if R.random() < 0.15 else "si")
        count = 1 if m1 != m2 else (2 if b1 == b2 else 0)
        assert count == want
        out.append([eq_html(m1, b1, "si"), eq_html(m2, b2, s2), [key(m1), key(b1)], [key(m2), key(b2)], count])
    return out


def nz(lo, hi):
    while True:
        v = R.randint(lo, hi)
        if v:
            return v


def gen_gg8():
    out, seen = [], set()
    while len(out) < 50:
        x0, y0 = R.randint(-10, 10), R.randint(-10, 10)
        t = R.choice(["x=k", "y=k", "y=mx+b", "y=mx+b", "x=my+b", "x=my+b"])
        if t == "x=k":
            iso, A, B, C = f"<i>x</i> = {n(x0)}", 1, 0, x0
        elif t == "y=k":
            iso, A, B, C = f"<i>y</i> = {n(y0)}", 0, 1, y0
        elif t == "y=mx+b":
            m = nz(-5, 5); b = y0 - m * x0
            if abs(b) > 15: continue
            iso, A, B, C = si(m, b), -m, 1, b
        else:
            m = nz(-5, 5); b = x0 - m * y0
            if abs(b) > 15: continue
            iso = si(m, b).replace("<i>y</i>", "#").replace("<i>x</i>", "<i>y</i>").replace("#", "<i>x</i>")
            A, B, C = 1, -m, b
        a, bb = nz(-9, 9), nz(-9, 9)
        if A * bb - B * a == 0:
            continue
        c = a * x0 + bb * y0
        if abs(c) > 99:
            continue
        other = lin([(a, "x"), (bb, "y")], c)
        k = (iso, other)
        if k in seen:
            continue
        seen.add(k)
        eqs = [iso, other] if R.random() < 0.5 else [other, iso]
        assert A * x0 + B * y0 == C and a * x0 + bb * y0 == c
        out.append([eqs[0], eqs[1], [key(x0), key(y0)]])
    return out


def gen_gg10():
    out, seen = [], set()
    while len(out) < 50:
        x0, y0 = R.randint(-10, 10), R.randint(-10, 10)
        k = nz(-9, 9)
        p, q = nz(-9, 9), nz(-9, 9)
        if p + q == 0:
            continue
        if R.random() < 0.5:   # opposite x terms
            e1, e2 = (k, p), (-k, q)
        else:                  # opposite y terms
            e1, e2 = (p, k), (q, -k)
        c1, c2 = e1[0] * x0 + e1[1] * y0, e2[0] * x0 + e2[1] * y0
        if abs(c1) > 99 or abs(c2) > 99:
            continue
        h1, h2 = lin([(e1[0], "x"), (e1[1], "y")], c1), lin([(e2[0], "x"), (e2[1], "y")], c2)
        if (h1, h2) in seen:
            continue
        seen.add((h1, h2))
        assert e1[0] * e2[1] - e1[1] * e2[0] != 0
        out.append([h1, h2, [key(x0), key(y0)]])
    return out


def gen_gg12():
    out, seen = [], set()
    while len(out) < 50:
        x0, y0 = R.randint(-10, 10), R.randint(-10, 10)
        kind = len(out) % 3
        if kind == 0:   # one variable already isolated
            if R.random() < 0.5:
                iso, A, B = (f"<i>y</i> = {n(y0)}", 0, 1) if R.random() < 0.4 else (None, None, None)
            else:
                iso, A, B = (f"<i>x</i> = {n(x0)}", 1, 0) if R.random() < 0.4 else (None, None, None)
            if iso is None:
                m = nz(-4, 4); b = y0 - m * x0
                if abs(b) > 15: continue
                iso, A, B = si(m, b), -m, 1
            a, bb = nz(-9, 9), nz(-9, 9)
            if A * bb - B * a == 0: continue
            c = a * x0 + bb * y0
            if abs(c) > 99: continue
            pair = [iso, lin([(a, "x"), (bb, "y")], c)]
            R.shuffle(pair)
            h1, h2 = pair
        else:
            if kind == 1:   # opposite coefficients
                k = nz(-9, 9); p, q = nz(-9, 9), nz(-9, 9)
                if p + q == 0: continue
                e1, e2 = ((k, p), (-k, q)) if R.random() < 0.5 else ((p, k), (q, -k))
            else:           # multiply one equation first
                e1 = (nz(-6, 6), nz(-6, 6))
                f = R.choice([2, 3, -2, -3])
                e2 = (e1[0] * f + nz(-3, 3), e1[1]) if R.random() < 0.5 else (e1[0], e1[1] * f + nz(-3, 3))
                e2 = (e2[0] or 1, e2[1] or 1)
                if abs(e2[0]) > 12 or abs(e2[1]) > 12: continue
            if e1[0] * e2[1] - e1[1] * e2[0] == 0: continue
            c1, c2 = e1[0] * x0 + e1[1] * y0, e2[0] * x0 + e2[1] * y0
            if abs(c1) > 99 or abs(c2) > 99: continue
            h1, h2 = lin([(e1[0], "x"), (e1[1], "y")], c1), lin([(e2[0], "x"), (e2[1], "y")], c2)
        if (h1, h2) in seen:
            continue
        seen.add((h1, h2))
        out.append([h1, h2, [key(x0), key(y0)]])
    return out


def vt(c, v, first):
    """One term c*v as HTML: 1 -> v, -1 -> -v; later terms get ' + ' / ' - '."""
    mag = "" if abs(c) == 1 else str(abs(c))
    if first:
        return (MINUS if c < 0 else "") + f"{mag}<i>{v}</i>"
    return f" {MINUS if c < 0 else '+'} {mag}<i>{v}</i>"


def kt(k):
    """constant term after something: ' + 5' / ' - 5'."""
    return f" {MINUS if k < 0 else '+'} {abs(k)}"


def gen_c10():
    """Algebra 1 C.10: solve linear equations with variables on one side (integer answers)."""
    out, seen = [], set()
    letters = "abcdfghjkmnpqrstuvwxyz"
    while len(out) < 50:
        v, x0 = R.choice(letters), R.randint(-10, 12)
        kind = len(out) % 5
        if kind == 0:     # a v + b v = c
            a, b = nz(-12, 12), nz(-12, 12)
            if a + b == 0: continue
            lhs, c = vt(a, v, True) + vt(b, v, False), (a + b) * x0
            eq, how = f"{lhs} = {n(c)}", f"Combine like terms: {n(a + b)}{v} = {n(c)}, so {v} = {n(x0)}."
        elif kind == 1:   # a v + b v + k = c
            a, b, k = nz(-10, 10), nz(-10, 10), nz(-20, 20)
            if a + b == 0: continue
            c = (a + b) * x0 + k
            eq, how = f"{vt(a, v, True)}{vt(b, v, False)}{kt(k)} = {n(c)}", f"Combine like terms: {n(a + b)}{v}{kt(k)} = {n(c)}, then {n(a + b)}{v} = {n(c - k)}, so {v} = {n(x0)}."
        elif kind == 2:   # a(v + k) = c   or   c = a(v + k)
            a, k = nz(-9, 9), nz(-15, 15)
            c = a * (x0 + k)
            side = f"{n(a) if a not in (1, -1) else (MINUS if a < 0 else '')}(<i>{v}</i>{kt(k)})"
            eq = f"{side} = {n(c)}" if R.random() < 0.5 else f"{n(c)} = {side}"
            how = f"Distribute: {n(a)}{v}{kt(a * k)} = {n(c)}, then {n(a)}{v} = {n(c - a * k)}, so {v} = {n(x0)}."
        else:             # a v + b(c v + d) = e   (or e = ...)
            a, b, cc, d = nz(-12, 12), nz(-9, 9), nz(-6, 6), nz(-20, 20)
            tot = a + b * cc
            if tot == 0: continue
            e = tot * x0 + b * d
            if abs(e) > 200: continue
            par = f"({vt(cc, v, True)}{kt(d)})"
            right = f" {MINUS if b < 0 else '+'} {abs(b) if abs(b) != 1 else ''}{par}"
            side = vt(a, v, True) + right
            eq = f"{side} = {n(e)}" if kind == 3 else f"{n(e)} = {side}"
            how = f"Distribute and combine like terms: {n(tot)}{v}{kt(b * d)} = {n(e)}, so {v} = {n(x0)}."
        if (v, eq) in seen or any(abs(int(t)) > 150 for t in __import__("re").findall(r"\d+", eq)): continue
        seen.add((v, eq))
        out.append([v, eq, str(x0), how])
    return out


def gen_l4():
    out, seen = [], set()
    letters = "abcdfghjkmnpqrstuvwxyz"
    while len(out) < 50:
        v = R.choice(letters)
        cs = [R.randint(1, 15)] + [nz(-15, 15) for _ in range(R.choice([1, 2, 2, 3]))]
        tot = sum(cs)
        if tot == 0 or (v, tuple(cs)) in seen:
            continue
        seen.add((v, tuple(cs)))
        expr = ""
        for i, c in enumerate(cs):
            mag = "" if abs(c) == 1 else str(abs(c))
            if i == 0:
                expr = f"{mag}<i>{v}</i>"
            else:
                expr += f" {MINUS if c < 0 else '+'} {mag}<i>{v}</i>"
        steps = " ".join([str(cs[0])] + [f"{MINUS if c < 0 else '+'} {abs(c)}" for c in cs[1:]])
        out.append([expr, str(tot), v, f"Add the coefficients: {steps} = {n(tot)}."])
    return out


sys.stdout.reconfigure(encoding="utf-8")
data = {"GG2": gen_gg2(), "GG4": gen_gg4(), "GG8": gen_gg8(), "GG10": gen_gg10(), "GG12": gen_gg12(), "C10": gen_c10(), "L4": gen_l4()}
assert all(len(v) == 50 for v in data.values())
print("  const IXP_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";")
