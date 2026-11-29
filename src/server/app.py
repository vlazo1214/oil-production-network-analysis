import os, re, json, pickle, hashlib, threading, logging
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Literal, Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import sim
from events import EVENTS
import reality

log = logging.getLogger("uvicorn.error")
DATA = Path(os.environ.get("DATA_DIR", "/data"))
# Expected columns: year, exporter_code, exporter, importer_code, importer, product, value_kUSD, quantity_tons
WEIGHT = "v" if os.environ.get("WEIGHT", "q").lower() in ("v", "value", "value_kusd") else "q"
WCOL = {"q": "quantity_tons", "v": "value_kUSD"}[WEIGHT]
PRODUCT = os.environ.get("PRODUCT") or None      # optional: keep only rows whose `product` equals this
YEAR_MIN = int(os.environ.get("YEAR_MIN", 2021))   # only years in YEAR_MIN..YEAR_MAX are loaded (other files/rows are ignored)
YEAR_MAX = int(os.environ.get("YEAR_MAX", 2024))

NETS: dict[int, dict] = {}                       # year -> {codes, names, W}
NAMES: dict[int, str] = {}
STATE = {"status": "loading"}
FOCUS: dict = {"russia": None, "ukraine": None}
META = {"numeric": True}
PRODUCTS: list = []
CACHE: dict = {}
POOL = ProcessPoolExecutor(max_workers=os.cpu_count() or 2)

app = FastAPI()


@app.exception_handler(RequestValidationError)
async def _bad(_: Request, e: RequestValidationError):
    return JSONResponse({"error": "; ".join(f"{'.'.join(map(str, x['loc'][1:]))}: {x['msg']}" for x in e.errors())}, 400)


# ------------------------------------------------------------------ data loading
def _clean_code(col):
    return col.astype(str).str.strip().str.replace(r"\.0$", "", regex=True)


def read_all():
    """Read every CSV in DATA into {year: (codes, W)}. Cached on file size/mtime so restarts are fast."""
    files = sorted(DATA.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"no CSV files found in {DATA}")
    sig = hashlib.md5(json.dumps([[f.name, f.stat().st_size, int(f.stat().st_mtime)] for f in files] + [WCOL, PRODUCT, YEAR_MIN, YEAR_MAX, "v5"]).encode()).hexdigest()[:12]
    cache = DATA / "cache" / f"nets_{sig}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())

    need = ["year", "exporter_code", "importer_code", WCOL]
    parts, names, products = [], {}, set()
    for f in files:
        header = pd.read_csv(f, nrows=0).columns
        missing = [c for c in need if c not in header]
        if missing:
            raise ValueError(f"{f.name}: missing column(s) {missing}; found {list(header)}")
        use = [c for c in ["year", "exporter_code", "exporter", "importer_code", "importer", "product", WCOL] if c in header]
        for ch in pd.read_csv(f, usecols=use, chunksize=1_000_000, na_values=["NA", ""],
                              dtype={"exporter_code": str, "importer_code": str}):
            STATE["status"] = f"reading {f.name}"
            ch = ch.assign(year=pd.to_numeric(ch["year"], errors="coerce"))
            ch = ch[(ch["year"] >= YEAR_MIN) & (ch["year"] <= YEAR_MAX)]      # years outside the range never enter any result
            if PRODUCT and "product" in ch:
                ch = ch[ch["product"].astype(str) == PRODUCT]
            if "product" in ch:
                products.update(ch["product"].dropna().astype(str).unique())
            ch = ch.assign(i=_clean_code(ch["exporter_code"]), j=_clean_code(ch["importer_code"]),
                           w=pd.to_numeric(ch[WCOL], errors="coerce"))
            for side, code in (("exporter", "i"), ("importer", "j")):
                if side in ch:
                    names.update(ch[[code, side]].dropna().drop_duplicates(code).itertuples(index=False, name=None))
            ch = ch.dropna(subset=["year", "w", "i", "j"])
            ch = ch[(ch["w"] > 0) & (ch["i"] != ch["j"])]
            parts.append(ch.groupby([ch["year"].astype(int), "i", "j"], as_index=False)["w"].sum())
    df = pd.concat(parts).groupby(["year", "i", "j"], as_index=False)["w"].sum()
    if df.empty:
        raise ValueError(f"no usable rows for years {YEAR_MIN}-{YEAR_MAX} (check the year range, the product filter and that quantities are positive)")

    # numeric country codes are used as-is; otherwise (e.g. ISO3) assign ids and keep the labels as names
    raw = sorted(set(df["i"]) | set(df["j"]))
    numeric = all(re.fullmatch(r"\d+", c) for c in raw)
    if numeric:
        idmap = {c: int(c) for c in raw}
    else:
        idmap = {c: k + 1 for k, c in enumerate(raw)}
    nm = {idmap[c]: str(names.get(c, c)) for c in raw}
    nets = {}
    for year, g in df.groupby("year"):
        a = g["i"].map(idmap).to_numpy()
        b = g["j"].map(idmap).to_numpy()
        codes = np.union1d(a, b)
        W = np.zeros((len(codes), len(codes)))
        W[np.searchsorted(codes, a), np.searchsorted(codes, b)] = g["w"].to_numpy()
        nets[int(year)] = (codes, W)
    out = {"nets": nets, "names": nm, "products": sorted(products), "numeric": numeric}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(pickle.dumps(out))
    return out


def find_focus():
    def find(key, default):
        for c, n in NAMES.items():
            if key in n.lower():
                return int(c)
        return default if any(default in n["codes"] for n in NETS.values()) else None
    FOCUS["russia"], FOCUS["ukraine"] = find("russia", 643), find("ukraine", 804)


def load_all():
    try:
        if not DATA.is_dir():
            raise FileNotFoundError(f"DATA_DIR {DATA} not found")
        d = read_all()
        NAMES.update(d["names"])
        PRODUCTS[:] = d["products"]
        META["numeric"] = d.get("numeric", True)
        if len(PRODUCTS) > 1:
            log.warning("file contains %d distinct products (%s ...); set PRODUCT to filter", len(PRODUCTS), PRODUCTS[:3])
        for year, (codes, W) in sorted(d["nets"].items()):
            NETS[year] = {"codes": codes, "names": [NAMES.get(int(c), str(c)) for c in codes], "W": W}
            log.info("loaded %s: %d countries, %d links", year, len(codes), int((W > 0).sum()))
        find_focus()
        STATE["status"] = "ready"
    except Exception as e:
        STATE["status"] = f"error: {e}"
        log.exception("loading failed")


@app.on_event("startup")
def _startup():
    threading.Thread(target=load_all, daemon=True).start()


def years():
    return sorted(NETS)


def ready_or_503():
    if STATE["status"] != "ready":
        return JSONResponse({"error": f"data not ready: {STATE['status']}"}, 503)


def pick_years(req_years: Optional[list[int]]):
    ys = req_years or years()
    bad = [y for y in ys if y not in NETS]
    if bad:
        raise ValueError(f"unknown year(s): {bad}")
    return ys


# ------------------------------------------------------------------ endpoints
@app.get("/api/status")
def status():
    return {"status": STATE["status"], "years": years(), "weight": WEIGHT, "focus": FOCUS, "products": PRODUCTS[:5], "codes_numeric": META["numeric"]}


@app.get("/api/summary")
def summary():
    if (r := ready_or_503()): return r
    if "summary" not in CACHE:
        CACHE["summary"] = {str(y): sim.year_summary(n["codes"], n["names"], n["W"], FOCUS["russia"], FOCUS["ukraine"]) for y, n in sorted(NETS.items())}
    return CACHE["summary"]


@app.get("/api/countries")
def countries():
    if (r := ready_or_503()): return r
    d = {int(c): nm for n in NETS.values() for c, nm in zip(n["codes"], n["names"])}
    return sorted(({"code": c, "name": nm} for c, nm in d.items()), key=lambda x: x["name"])


# Country groups for "remove them together" tests; each member lists accepted spellings (matched on country name).
GROUPS = [
    ("gulf", "Persian Gulf producers", [["Saudi Arabia"], ["United Arab Emirates"], ["Kuwait"], ["Iraq"], ["Qatar"],
                                         ["Oman"], ["Bahrain"], ["Iran", "Iran (Islamic Republic of)"]]),
    ("russia_ukraine", "Russia & Ukraine", [["Russian Federation", "Russia"], ["Ukraine"]]),
    ("north_america", "North America", [["USA", "United States of America", "United States"], ["Canada"], ["Mexico"]]),
    ("west_africa", "West Africa", [["Nigeria"], ["Angola"], ["Ghana"], ["Equatorial Guinea"], ["Gabon"], ["Congo"], ["Cameroon"]]),
    ("fsu", "Former Soviet exporters", [["Russian Federation", "Russia"], ["Kazakhstan"], ["Azerbaijan"], ["Turkmenistan"], ["Ukraine"]]),
]


def name_index() -> dict[str, tuple[int, str]]:
    """Casefolded country name -> (code, name), across all loaded years."""
    by_name: dict[str, tuple[int, str]] = {}
    for n in NETS.values():
        for c, nm in zip(n["codes"], n["names"]):
            by_name.setdefault(nm.strip().casefold(), (int(c), nm))
    return by_name


def resolve(by_name, alts):
    return next((by_name[x.casefold()] for x in alts if x.casefold() in by_name), None)


@app.get("/api/groups")
def groups():
    if (r := ready_or_503()): return r
    by_name = name_index()
    out = []
    for gid, label, members in GROUPS:
        found = [f for alts in members if (f := resolve(by_name, alts))]
        if len(found) >= 2:
            out.append({"id": gid, "label": label, "members": [{"code": c, "name": nm} for c, nm in found]})
    return out


def resolved_events() -> dict[str, dict]:
    """Events from events.py with country names resolved to codes: {id: event}."""
    if "events_resolved" not in CACHE:
        by_name, out = name_index(), {}
        for ev in EVENTS:
            cuts = []
            for c in ev.get("cuts", []):
                if not (e := resolve(by_name, c["from"])): continue
                imps = None if c.get("to") is None else [f for alts in c["to"] if (f := resolve(by_name, alts))]
                if imps == []: continue
                cuts.append({"exporter": e, "importers": imps, "reduction": float(c["reduction"])})
            off = [f for alts in ev.get("offline", []) if (f := resolve(by_name, alts))]
            out[ev["id"]] = {**ev, "cuts": cuts, "offline": off}
        CACHE["events_resolved"] = out
    return CACHE["events_resolved"]


@app.get("/api/events")
def events():
    if (r := ready_or_503()): return r
    if "events" not in CACHE:
        ys, res = years(), []
        for ev in resolved_events().values():
            yr = int(ev["date"][:4])
            sims = bool(ev["cuts"] or ev["offline"])
            observed = {}
            if sims:
                for y in ys:
                    n = NETS[y]
                    idx = {int(c): k for k, c in enumerate(n["codes"])}
                    W, m = n["W"], np.zeros(n["W"].shape, bool)
                    for c in ev["cuts"]:
                        if (i := idx.get(c["exporter"][0])) is None: continue
                        if c["importers"] is None: m[i] = True
                        else: m[i, [idx[k] for k, _ in c["importers"] if k in idx]] = True
                    for k, _ in ev["offline"]:
                        if k in idx: m[:, idx[k]] = True
                    observed[str(y)] = float(W[m].sum())
            before = [y for y in ys if y < yr]
            pt = lambda t: {"code": t[0], "name": t[1]}
            res.append({**{k: v for k, v in ev.items() if k not in ("cuts", "offline", "redirect")},
                        "redirect": bool(ev.get("redirect", True)), "simulatable": sims,
                        "cuts": [{"exporter": pt(c["exporter"]), "importers": None if c["importers"] is None else [pt(x) for x in c["importers"]],
                                  "reduction": c["reduction"]} for c in ev["cuts"]],
                        "offline": [pt(x) for x in ev["offline"]],
                        "test_year": (before[-1] if before else ys[0]) if ys else None, "observed": observed})
        CACHE["events"] = res
    return CACHE["events"]


@app.get("/api/network")
def network(year: Optional[int] = None):
    if (r := ready_or_503()): return r
    year = year or years()[0]
    if year not in NETS:
        return JSONResponse({"error": "unknown year"}, 404)
    if ("net", year) not in CACHE:
        n = NETS[year]
        CACHE[("net", year)] = sim.network_payload(n["codes"], n["names"], n["W"], year)
    return CACHE[("net", year)]


@app.get("/api/country")
def country(year: int, code: int):
    """Profile of one country in one year: volumes, ranks, main partners, and its history across years."""
    if (r := ready_or_503()): return r
    if year not in NETS:
        return JSONResponse({"error": "unknown year"}, 404)
    n = NETS[year]
    idx = np.flatnonzero(n["codes"] == code)
    if not len(idx):
        return JSONResponse({"error": "country does not trade in this year"}, 404)
    i, W, tot = int(idx[0]), n["W"], n["W"].sum()
    ex, im = W.sum(1), W.sum(0)

    def partners(v):
        return [{"code": int(n["codes"][k]), "name": n["names"][k], "volume": float(v[k]), "share": float(100 * v[k] / v.sum())}
                for k in np.argsort(v)[::-1][:6] if v[k] > 0]

    def flows(v):
        return [{"code": int(n["codes"][k]), "volume": float(v[k])} for k in np.argsort(v)[::-1] if v[k] > 0]

    hist = {}
    for y, m in sorted(NETS.items()):
        k = np.flatnonzero(m["codes"] == code)
        e = float(m["W"][k[0]].sum()) if len(k) else 0.0
        im_ = float(m["W"][:, k[0]].sum()) if len(k) else 0.0
        hist[str(y)] = {"exports": e, "imports": im_, "export_share": 100 * e / m["W"].sum()}
    return {"code": code, "name": n["names"][i], "year": year, "exports": float(ex[i]), "imports": float(im[i]),
            "export_share": float(100 * ex[i] / tot), "import_share": float(100 * im[i] / tot),
            "export_rank": int((ex > ex[i]).sum() + 1) if ex[i] > 0 else None,
            "import_rank": int((im > im[i]).sum() + 1) if im[i] > 0 else None,
            "n_buyers": int((W[i] > 0).sum()), "n_suppliers": int((W[:, i] > 0).sum()),
            "top_buyers": partners(W[i]) if ex[i] > 0 else [], "top_suppliers": partners(W[:, i]) if im[i] > 0 else [],
            "flows_out": flows(W[i]), "flows_in": flows(W[:, i]), "history": hist}


class RobReq(BaseModel):
    mode: Literal["node", "edge"] = "node"
    years: Optional[list[int]] = None
    strategies: list[str] = ["random"]
    steps: int = Field(20, ge=2, le=100)
    max_frac: float = Field(0.2, gt=0, le=1)
    runs: int = Field(10, ge=1, le=200)
    adaptive: bool = False
    surge: float = Field(0.1, ge=0, le=5)
    newlinks: bool = False


@app.post("/api/robustness")
def robustness(b: RobReq):
    if (r := ready_or_503()): return r
    try:
        ys = pick_years(b.years)
        allowed = sim.NODE_STRATS if b.mode == "node" else sim.EDGE_STRATS
        if not b.strategies or any(s not in allowed for s in b.strategies):
            raise ValueError(f"strategies for {b.mode} mode must be from {allowed}")
    except ValueError as e:
        return JSONResponse({"error": str(e)}, 400)
    jobs = [(y, s, POOL.submit(sim.curve, NETS[y]["W"], b.mode, s, b.steps, b.max_frac, b.runs, b.adaptive,
                               b.surge, b.newlinks, 42 + q)) for q, (y, s) in enumerate((y, s) for y in ys for s in b.strategies)]
    res: dict = {}
    for y, s, fut in jobs:
        res.setdefault(str(y), {})[s] = fut.result()
    return {"results": res}


class RealReq(BaseModel):
    mode: Literal["node", "edge"] = "node"
    years: Optional[list[int]] = None
    steps: int = Field(20, ge=2, le=100)
    max_frac: float = Field(0.2, gt=0, le=1)
    surge: float = Field(0.1, ge=0, le=5)
    newlinks: bool = False


@app.post("/api/robustness/reality")
def robustness_reality(b: RealReq):
    """For every pair of chosen years (a < b): what the real network did between them, next to the simulated removals."""
    if (r := ready_or_503()): return r
    try:
        ys = pick_years(b.years)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, 400)
    jobs = [(a, c, POOL.submit(reality.pair, NETS[a]["codes"], NETS[a]["names"], NETS[a]["W"], NETS[c]["codes"], NETS[c]["W"],
                               b.mode, b.steps, b.max_frac, b.surge, b.newlinks))
            for i, a in enumerate(ys) for c in ys[i + 1:]]
    return {"results": {f"{a}-{c}": {"base": a, "to": c, **fut.result()} for a, c, fut in jobs}}


class SenReq(BaseModel):
    years: Optional[list[int]] = None
    mode: Literal["node", "edge"] = "node"
    surge: float = Field(0.1, ge=0, le=5)
    newlinks: bool = False
    top: int = Field(15, ge=1, le=50)
    focus_k: int = Field(10, ge=1, le=50)


@app.post("/api/sensitivity")
def sensitivity(b: SenReq):
    """Every exporter (node mode) or each of the heaviest routes (edge mode) removed alone, per year."""
    if (r := ready_or_503()): return r
    try:
        ys = pick_years(b.years)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, 400)
    jobs = [(y, POOL.submit(sim.sensitivity, NETS[y]["codes"], NETS[y]["names"], NETS[y]["W"], b.mode, b.surge,
                            b.newlinks, b.top, b.focus_k)) for y in ys]
    return {"results": {str(y): fut.result() for y, fut in jobs}}


class Cut(BaseModel):
    code: int
    reduction: float = Field(1.0, ge=0, le=1)


class ScReq(BaseModel):
    years: Optional[list[int]] = None
    countries: list[Cut] = []
    events: list[str] = []
    surge: float = Field(0.1, ge=0, le=5)
    newlinks: bool = True


@app.post("/api/scenario")
def scenario(b: ScReq):
    if (r := ready_or_503()): return r
    try:
        ys = pick_years(b.years)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, 400)
    if not b.countries and not b.events:
        return JSONResponse({"error": "select at least one country or event"}, 400)
    evs = resolved_events()
    if (bad := [e for e in b.events if e not in evs]):
        return JSONResponse({"error": f"unknown event(s): {', '.join(bad)}"}, 400)
    reds = {c.code: c.reduction for c in b.countries}
    routes, offline = {}, set()
    for eid in b.events:
        ev, rd = evs[eid], bool(evs[eid].get("redirect", True))
        offline.update(k for k, _ in ev["offline"])
        for c in ev["cuts"]:
            for m in ([None] if c["importers"] is None else [k for k, _ in c["importers"]]):
                key = (c["exporter"][0], m)
                r0, rd0 = routes.get(key, (0.0, True))
                routes[key] = (max(r0, c["reduction"]), rd0 and rd)
    out = {}
    for y in ys:
        n = NETS[y]
        later = {yy: (NETS[yy]["codes"], NETS[yy]["W"]) for yy in years() if yy > y}   # real networks to compare the prediction with
        out[str(y)] = {**sim.scenario(n["codes"], n["names"], n["W"], reds, b.surge, b.newlinks, routes, offline, later), "events": list(b.events)}
    return {"results": out}
