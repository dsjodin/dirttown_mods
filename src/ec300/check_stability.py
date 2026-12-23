"""Hur val haller ledkedjan ihop med full skopa? Samma matt som src/fg2428/check_stability.py (1 = blir aldrig klar).
Kor: python check_stability.py maskin.toml redskap.toml last_kg led [led ...]"""
import sys, tomllib
import numpy as np


def turned(doc):
    """tyngdpunkt, massa och troghet (3x3) for varje kropp i startlaget"""
    T = {doc["body"][0]["name"]: (np.eye(3), np.zeros(3))}; J = []
    for j in doc["joint"]:
        R, t = T[j["parent"]]; a = np.radians(j.get("start_deg", 0)); x = np.array(j["axis"], float); p = np.array(j["at"], float); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); r = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        J.append((j, R @ p + t, R @ x)); T[j["child"]] = (R @ r, R @ (p - r @ p) + t)
    B = {}
    for b in doc["body"]:
        R, t = T[b["name"]]; I = b.get("inertia")
        if I is None: h = b["inertia_box"]; a, y, c = h if not isinstance(h[0], dict) else h[0]["box"]; I = [b["mass"] / 3 * v for v in (y * y + c * c, a * a + c * c, a * a + y * y)]
        B[b["name"]] = [R @ np.array(b["center_of_mass"], float) + t, b["mass"], R @ np.diag(I) @ R.T]
    return B, J


def rate(doc, tool, load, first):
    B, J = turned(doc); head = doc["bracket"]["body"]; c, m, I = B[head]; M = tool["body"][0]["mass"] + load; hk = tool["hooks"]["offset"]; h = -hk[1] * .75; tc = np.array(doc["bracket"]["bar"], float) - [0, h, 0]
    s = np.array(tool["body"][0]["shape"][0]["box"][:1] * 3) * .6; g = (c * m + tc * M) / (m + M)      # redskapet sitter fast i fastet
    pt = lambda mm, d: mm * (d @ d * np.eye(3) - np.outer(d, d)); B[head] = [g, m + M, I + pt(m, c - g) + pt(M, tc - g) + np.eye(3) * M * s[0] ** 2 * .67]
    js = []; hung = set()
    for j, p, x in J:
        if j["name"] == first or j["parent"] in hung: js.append((j, p, x)); hung.add(j["child"])
    n = [js[0][0]["parent"]] + [j["child"] for j, *_ in js]; W = np.zeros((6 * len(n),) * 2); rows = []
    for i, k in enumerate(n): W[6 * i:6 * i + 3, 6 * i:6 * i + 3] = np.eye(3) / B[k][1]; W[6 * i + 3:6 * i + 6, 6 * i + 3:6 * i + 6] = np.linalg.inv(B[k][2])
    for j, p, x in js:
        u = np.cross(x, [0, 1, 0] if abs(x[1]) < .9 else [0, 0, 1]); v = np.cross(x, u); blk = []
        for d, lin in [(x, 0), (u, 0), (v, 0)] + [(e, 1) for e in np.eye(3)]:
            r = np.zeros(6 * len(n))
            for k, sg in (("parent", -1), ("child", 1)):
                i = 6 * n.index(j[k])
                if lin: r[i:i + 3] = sg * d; r[i + 3:i + 6] = sg * np.cross(p - B[j[k]][0], d)
                else: r[i + 3:i + 6] = sg * d
            rows.append(r)
    A = np.array(rows); K = A @ W @ A.T; return max(abs(np.linalg.eigvals(np.linalg.solve(np.tril(K), np.triu(K, 1)))))


if __name__ == "__main__":
    a, b = (tomllib.load(open(p, "rb")) for p in sys.argv[1:3])
    for f in sys.argv[4:]: print("%-10s %.4f" % (f, rate(a, b, float(sys.argv[3]), f)))
