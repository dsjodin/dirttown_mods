"""Volvos matt mot modellens leder: slag, rackvidd, djup och lankagets hela rorelse"""
from spec import *
J = {j[0]: j for j in JOINTS}; R = lambda n: J[n][6:8]


def pose(boom, arm, curl=0):
    """ledvinklar som i spelet -> flyttar punkter pa stickan och pa redskapsfastet"""
    f = lambda p: rot(rot(p, A, arm), BF, boom)
    return f, lambda p: f(rot(p, T, -curl))


CB, P, Q = CYLS[0][2], CYLS[0][4], CYLS[2][2]
TOOTH = rot((0, T[1] - BUCKET_R, T[2]), T, -LEVEL)          # Volvos skopa direkt pa stickan


def lengths(n):
    """cylinderns kortaste och langsta lage over ledens hela rorelse"""
    lo, hi = R(n); a = [lo + (hi - lo) * i / 60 for i in range(61)]
    v = [dist(CB, rot(P, BF, x)) if n == "boom" else dist(Q, rot(C, A, x)) if n == "arm" else dist(D, knee(rot(B, T, -x))) for x in a]
    return min(v), max(v)


if __name__ == "__main__":
    for n, s in (("boom", 1.480), ("arm", 1.745), ("curl", 1.140)): a, b = lengths(n); print("%-5s cylinder %.2f till %.2f m, slag %.2f (Volvo %.2f)" % (n, a, b, b - a, s))
    best = {"rackvidd": (0, 10.715), "djup": (0, 7.345), "hojd": (0, 9.99)}
    steps = lambda n, k: [R(n)[0] + (R(n)[1] - R(n)[0]) * i / k for i in range(k + 1)]
    for bo in steps("boom", 36):
        for ar in steps("arm", 32):
            for cu in steps("curl", 34):
                p = pose(bo, ar, cu)[1](TOOTH)
                for k, v in (("rackvidd", p[2] if p[1] < .3 else 0), ("djup", -p[1]), ("hojd", p[1])): best[k] = (max(best[k][0], v), best[k][1])
    print({k: "%.2f m (Volvo %.2f)" % v for k, v in best.items()})
    # bomcylindrarna ska ga fria fran hytten (inre vagg x = 0,454) och bommens livplat (0,207)
    for c in CYLS[:2]:
        x = abs(c[2][0]); r = c[8]; print(c[0], "fritt mot hytt %.3f, mot bom %.3f m" % (.454 - x - r, x - r - .207)); assert .454 - x - r > 0 and x - r > .207
    for n, y in FLOOR.items(): print("startlage: %s %.2f m over marken" % (n, M0[1] + y)); assert M0[1] + y > .15
