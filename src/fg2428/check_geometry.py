"""Kor varje led fran min till max och kontrollerar att kolvarna racker till och ryms."""
import itertools, math, sys
import bpy  # maste laddas fore mathutils
from mathutils import Matrix, Vector as V
import spec

def pose(q):
    T = {"front": Matrix(), "guide_carrier": Matrix()}
    for n, kind, p, c, at, ax, lo, hi, st in spec.JOINTS:
        a = Matrix.Translation(V(at))
        m = Matrix.Rotation(math.radians(q[n]), 4, V(ax)) if kind == "hinge" else Matrix.Translation(V(ax) * q[n])
        T[c] = T[p] @ a @ m @ a.inverted()
    return T

def run(verbose=True):
    J = {j[0]: j for j in spec.JOINTS}
    up = {j[3]: j for j in spec.JOINTS}
    bad = 0
    for c in spec.CYLS:
        name, ba, pa, bb, pb, tube, rod, back = c[:8]
        def chain(b):
            o = []
            while b in up: o.append(up[b][0]); b = up[b][2]
            return o
        rel = set(chain(ba)) ^ set(chain(bb))
        L = []
        ks = sorted(rel)
        for combo in itertools.product(*[[J[k][6] + (J[k][7] - J[k][6]) * i / 6 for i in range(7)] for k in ks]):
            q = {k: 0 for k in J}; q.update(zip(ks, combo))
            T = pose(q)
            L.append((T[ba] @ V(pa) - T[bb] @ V(pb)).length)
        lo, hi = min(L), max(L)
        # stangen maste rymmas i roret (inkl. delen bakom fastet) och na in i det vid fullt utslag
        ok = rod - lo <= back + 1e-6 and tube <= lo + .03 and hi <= tube + rod - .03
        bad += not ok
        if verbose: print(f"{'ok ' if ok else 'FEL'} {name:9} {lo:.2f}..{hi:.2f} ror {tube:.2f}+{back:.2f} stang {rod:.2f}  {ks}")
    return bad

if __name__ == "__main__":
    sys.exit(1 if run() else 0)
