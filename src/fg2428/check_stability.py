"""Hur val hinner en stegvis fysiklosare halla ihop lederna? En latt del som bar en tung gor att redskapet skakar.

Matt: storsta egenvardet for Gauss-Seidel over ledkedjan (1 = blir aldrig klar). Spelets egen losare ar okand,
sa talet jamfors med Narke 940, som star still i spelet: spridaren dar har 0,987 och mittbladet 0,974.
"""
import os, sys, tomllib
import numpy as np
LIMIT = {"rear_turn": 0.985, "height": 0.980, "front_lift": 0.980}

def rate(doc, first):
    """egenvardet for kedjan som hanger i leden `first`"""
    B = {b["name"]: b for b in doc["body"]}; js = []; hung = set()
    for j in doc["joint"]:
        if j["name"] == first or j["parent"] in hung: js.append(j); hung.add(j["child"])
    names = [js[0]["parent"]] + [j["child"] for j in js]; W = []; J = []
    for n in names:
        m, (a, b, c) = B[n]["mass"], B[n]["inertia_box"]
        W += [1 / m] * 3 + [3 / m / (b * b + c * c), 3 / m / (a * a + c * c), 3 / m / (a * a + b * b)]
    for j in js:
        p, ax = np.array(j["at"], float), np.array(j["axis"], float); u = np.cross(ax, [0, 1, 0] if abs(ax[1]) < .9 else [0, 0, 1]); v = np.cross(ax, u)
        ends = [(6 * names.index(j[k]), p - np.array(B[j[k]]["center_of_mass"], float), s) for k, s in (("parent", -1), ("child", 1))]
        for n, linear in [(ax, j["kind"] == "slider"), (u, 0), (v, 0)] + ([(ax, 0), (u, 1), (v, 1)] if j["kind"] == "slider" else [(e, 1) for e in np.eye(3)]):
            r = np.zeros(6 * len(names))
            for i, arm, s in ends:
                if linear: r[i:i + 3] = s * n; r[i + 3:i + 6] = s * np.cross(arm, n)
                else: r[i + 3:i + 6] = s * n
            J.append(r)
    J = np.array(J); K = J * W @ J.T
    return max(abs(np.linalg.eigvals(np.linalg.solve(np.tril(K), np.triu(K, 1)))))

if __name__ == "__main__":
    doc = tomllib.load(open(sys.argv[1], "rb"))
    for f in sys.argv[2:]: print(f"{f:12} {rate(doc, f):.4f}")
