import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(ROOT, "logs")
OUT = os.path.join(ROOT, "arm", "pick_map.json")


def main():
    cells = {"L": {}, "R": {}}
    meta = {"bottle_dia": None, "sources": []}
    for path in sorted(glob.glob(os.path.join(LOGS, "cad_*_[LR].json"))):
        r = json.load(open(path))
        meta["sources"].append(os.path.basename(path))
        meta["bottle_dia"] = r.get("bottle_dia")
        for p in r["picks"]:
            key = "%g,%g" % (p["dx"], p["dy"])
            cells[p["side"]][key] = bool(p["ok"])
    out = {"meta": meta, "ok": {s: sorted([[float(k.split(",")[0]), float(k.split(",")[1])] for k, v in c.items() if v]) for s, c in cells.items()},
           "bad": {s: sorted([[float(k.split(",")[0]), float(k.split(",")[1])] for k, v in c.items() if not v]) for s, c in cells.items()}}
    json.dump(out, open(OUT, "w"), indent=0)
    print("%s: L %d ok / %d bad, R %d ok / %d bad" % (OUT, len(out["ok"]["L"]), len(out["bad"]["L"]), len(out["ok"]["R"]), len(out["bad"]["R"])))


if __name__ == "__main__":
    main()
