"""Volvos matt mot modellens leder: slag, rackvidd, djup och lankagets hela rorelse"""
from spec import *
def pose(boom, arm, curl=0):
    f = lambda p: rot(rot(p, A, arm), BF, boom)
    return f, lambda p: f(rot(p, T, curl))
BC, Q, P = (0, 1.50, .90), (0, BF[1] + AQ[0], BF[2] + AQ[1]), (0, BF[1] + BP[0], BF[2] + BP[1])
if __name__ == "__main__":
    J = {j[0]: j for j in JOINTS}; r = lambda n: J[n][6:8]
    cyl = {"bom": [dist(BC, rot(P, BF, a)) for a in r("boom_lift")], "sticka": [dist(Q, rot(C, A, a)) for a in r("arm_reach")]}
    ks = [(a, knee(rot(B, T, a))) for a in range(r("bucket_curl")[0], r("bucket_curl")[1] + 1, 5)]; cyl["skopa"] = [dist(D, ks[0][1]), dist(D, ks[-1][1])]
    for n, s in (("bom", 1.530), ("sticka", 1.700), ("skopa", 1.285)): print("%-7s langd %.2f till %.2f, slag %.2f (Volvo %.2f)" % (n, *cyl[n], abs(cyl[n][1] - cyl[n][0]), s))
    print("skopled:", [(a, round(dist(D, k), 2), *(round(v) for v in linkage(a))) for a, k in ks][::3])
    tooth = (0, T[1] - BUCKET_R, T[2]); best = {"rackvidd": (0, 11.22), "djup": (0, 7.59), "hojd": (0, 10.37)}
    for bo in range(-45, 61, 3):
        for ar in range(r("arm_reach")[0], r("arm_reach")[1] + 1, 4):
            for cu in range(r("bucket_curl")[0], r("bucket_curl")[1] + 1, 5):
                p = pose(bo, ar, cu)[1](tooth)
                for k, v in (("rackvidd", p[2]), ("djup", -p[1]), ("hojd", p[1])): best[k] = (max(best[k][0], v), best[k][1])
    print({k: "%.2f m (Volvo %.2f)" % v for k, v in best.items()})
    # bomcylindrarna ska ga fria fran hytten (inre vagg x = 0,47) och bommens livplat (0,222)
    for c in CYLS[:2]:
        x = abs(c[2][0]); r = c[8]; print(c[0], "fritt mot hytt %.3f, mot bom %.3f m" % (.47 - x - r, x - r - .222)); assert .47 - x - r > 0 and x - r > .222
    s0 = {n: start(n) for n in ("boom_lift", "arm_reach", "bucket_curl")}; tip = tool(0, 0, H_PIN + BUCKET_R); lo = min(pose(s0["boom_lift"], s0["arm_reach"], s0["bucket_curl"])[1](p)[1] for p in (tip, tool(0, -.8, H_PIN + .9), tool(0, .8, H_PIN + .9), tool(0, -.6, H_PIN + 1.4), tool(0, .6, H_PIN + 1.4)))
    print("startlage: skopans lagsta punkt cirka %.2f m over marken" % lo); assert lo > .05
