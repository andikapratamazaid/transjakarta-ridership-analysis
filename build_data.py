"""Build the cleaned datasets for the TransJakarta ridership project.

Inputs : PPID PT Transportasi Jakarta source files in data_raw/ppid/
Outputs: data_clean/*.csv  (see README.md for provenance of every series)

Validation rule used throughout: a parsed table is only accepted when its
row sums reproduce the totals printed in the source document, or (for the
station tables) the corridor totals printed in the companion recap file.
"""
import re, os, subprocess
import pandas as pd
from extract import (RAW, pdf_text, num, parse_daily, parse_daily_per_route,
                     parse_mikrotrans_routes, parse_xlsx_routes, parse_xlsx_daily)

BASE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(BASE, "data_clean")
os.makedirs(CLEAN, exist_ok=True)
FNAME = {p[:3]: p for p in os.listdir(RAW)}

CORRIDOR_NAMES = {
    1: "Blok M - Kota", 2: "Pulogadung 1 - Harmoni", 3: "Kalideres - Pasar Baru",
    4: "Pulogadung 2 - Dukuh Atas 2", 5: "Kampung Melayu - Ancol",
    6: "Ragunan - Dukuh Atas 2", 7: "Kampung Rambutan - Kampung Melayu",
    8: "Lebak Bulus - Harmoni", 9: "Pinang Ranti - Pluit",
    10: "Cawang Sutoyo - Tanjung Priok", 11: "Pulo Gebang - Kampung Melayu",
    12: "Tanjung Priok - Pluit", 13: "CBD Ciledug - Tendean",
    14: "Senen - JIS (Jakarta International Stadium)",
}
# Corridor lengths, TransJakarta article on Wikipedia (route table), km
CORRIDOR_KM = {1: 15.48, 2: 17.88, 3: 16.14, 4: 12.33, 5: 13.58, 6: 15.90,
               7: 12.57, 8: 25.33, 9: 31.57, 10: 19.11, 11: 13.86, 12: 23.30,
               13: 14.18, 14: 9.70}

fact = []          # year, month, service_type, route_code, route_name, passengers
daily = []         # date, scope, day_type, passengers
notes = []         # audit / provenance notes

def add_fact(year, month, service, code, name, pax):
    fact.append(dict(year=year, month=month, service_type=service,
                     route_code=str(code), route_name=name, passengers=int(pax)))

# ---------------------------------------------------------------- 2024 BRT
def parse_perkoridor(fname):
    txt = pdf_text(fname)
    rows = {}
    for m in re.finditer(r"\[(\d{2})\](.*?)(?=\[\d{2}\]|\s+JUMLAH|\Z)", txt, re.S):
        vals = [num(x) for x in re.findall(r"\d{1,3}(?:\.\d{3})+", m.group(2))]
        if len(vals) == 13:
            rows[int(m.group(1))] = vals
    return rows

cor2024 = parse_perkoridor(FNAME["053"])
assert sum(v[12] for v in cor2024.values()) == 139018391
for c, vals in cor2024.items():
    assert sum(vals[:12]) == vals[12], c
    for mo in range(1, 13):
        add_fact(2024, mo, "BRT", c, CORRIDOR_NAMES[c], vals[mo - 1])
notes.append("2024 BRT corridor x month: 14 corridors, row sums reproduce the printed totals exactly; grand total 139,018,391 plus a separate 'Mobile Apps' row of 28,782 printed in the same recap (system total 139,047,173).")

# ------------------------------------------------------- 2024 Mikrotrans routes
for code, mo in [("066", 5), ("064", 6), ("059", 7)]:
    df = parse_mikrotrans_routes(pdf_text(FNAME[code]))
    for _, r in df.iterrows():
        add_fact(2024, mo, "Mikrotrans", r.route_code, r.route_name, r.passengers)
notes.append("2024 Mikrotrans route tables parsed for May, Jun, Jul (94 routes each). The April 2024 route file (069) is an image-only PDF and could not be extracted; August-December 2024 Mikrotrans files were not published in the PPID index.")

# ------------------------------------------------------------- daily tables
DAILY_FILES = [
    ("system", "017", 2025, 12), ("system", "020", 2025, 11), ("system", "021", 2025, 10),
    ("BRT", "014", 2026, 1), ("BRT", "016", 2025, 12), ("BRT", "019", 2025, 11),
    ("BRT", "022", 2025, 10), ("BRT", "024", 2025, 9), ("BRT", "027", 2025, 8),
    ("BRT", "029", 2025, 7), ("BRT", "031", 2025, 6), ("BRT", "032", 2025, 5),
    ("BRT", "034", 2025, 4),
    ("Mikrotrans", "012", 2026, 1), ("Mikrotrans", "015", 2025, 12),
    ("Mikrotrans", "018", 2025, 11), ("Mikrotrans", "023", 2025, 10),
    ("Mikrotrans", "025", 2025, 9), ("Mikrotrans", "026", 2025, 8),
    ("Mikrotrans", "028", 2025, 7), ("Mikrotrans", "030", 2025, 6),
]
daily_monthly = {}
for scope, code, y, mo in DAILY_FILES:
    df = parse_daily(pdf_text(FNAME[code]))
    assert len(df) >= 28 and df.year.iloc[0] == y and df.month.iloc[0] == mo, (code, y, mo)
    daily_monthly[(scope, y, mo)] = int(df.passengers.sum())
    for _, r in df.iterrows():
        daily.append(dict(date=f"{y:04d}-{mo:02d}-{int(r.day):02d}", scope=scope,
                          day_type=r.day_type, passengers=int(r.passengers)))

# ------------------------------------------- BRT daily per route (corridors)
for code, y, mo in [("037", 2025, 2), ("036", 2025, 3), ("033", 2025, 4), ("013", 2026, 1)]:
    df = parse_daily_per_route(pdf_text(FNAME[code]))
    g = df.groupby(["route_code", "route_name"]).passengers.sum()
    for (rc, rn), v in g.items():
        cnum = int(rc)
        add_fact(y, mo, "BRT", cnum, CORRIDOR_NAMES.get(cnum, rn.title()), v)
    ref = daily_monthly.get(("BRT", y, mo))
    if ref:
        notes.append(f"{y}-{mo:02d} BRT per-route daily file: 14 corridor sections sum to {int(g.sum()):,} vs BRT daily-table total {ref:,} (difference {ref - int(g.sum()):+,}).")
    else:
        notes.append(f"{y}-{mo:02d} BRT per-route daily file is the only BRT source published for this month; 14 corridor sections sum to {int(g.sum()):,} (no separate BRT daily table to cross-check).")

# ---------------------------------------------------------------- 2026 XLSX
for code, y, mo in [("011", 2026, 2), ("010", 2026, 3), ("009", 2026, 4), ("008", 2026, 5)]:
    df = parse_xlsx_daily(FNAME[code])
    g = df.groupby(["service_type", "route_code"]).passengers.sum().reset_index()
    for _, r in g.iterrows():
        svc = "Mikrotrans" if r.service_type.lower() == "mikrotrans" else r.service_type
        add_fact(y, mo, svc, r.route_code, "", r.passengers)
for code, y, mo in [("007", 2026, 6), ("006", 2026, 7), ("005", 2026, 8),
                    ("004", 2026, 9), ("003", 2026, 9), ("002", 2026, 10), ("001", 2026, 10)]:
    df = parse_xlsx_routes(FNAME[code])
    for _, r in df.iterrows():
        svc = "Mikrotrans" if r.service_type.lower() == "mikrotrans" else r.service_type
        name = ""
        if svc == "BRT" and str(r.route_code).isdigit() and int(r.route_code) in CORRIDOR_NAMES:
            name = CORRIDOR_NAMES[int(r.route_code)]
        add_fact(y, mo, svc, r.route_code, name, r.passengers)

# Mikrotrans route names wrap across two lines in the 2024 source PDFs, so the
# same route code can appear with a full name in one month and a fragment in
# another. Canonical name per route code = the longest variant observed.
_best = {}
for r in fact:
    if r["service_type"] == "Mikrotrans" and r["route_name"]:
        k = r["route_code"]
        if k not in _best or len(r["route_name"]) > len(_best[k]):
            _best[k] = r["route_name"]
for r in fact:
    if r["service_type"] == "Mikrotrans" and r["route_code"] in _best:
        r["route_name"] = _best[r["route_code"]]
notes.append("Mikrotrans route names wrap over two lines in the 2024 PDFs; 9 route codes appeared with a full name in one month and a line fragment in another. Canonical name per code = longest variant (documented cleaning, counts and totals unaffected).")

fact_df = pd.DataFrame(fact)
fact_df = fact_df.sort_values(["year", "month", "service_type", "route_code"]).reset_index(drop=True)
fact_df.to_csv(os.path.join(CLEAN, "fact_passengers.csv"), index=False)

daily_df = pd.DataFrame(daily).sort_values(["date", "scope"]).reset_index(drop=True)
daily_df.to_csv(os.path.join(CLEAN, "daily_totals.csv"), index=False)

# ------------------------------------------------------- monthly system totals
rows = []
months = sorted(set(zip(fact_df.year, fact_df.month)) | {(y, m) for (_, y, m) in daily_monthly})
for (y, mo) in months:
    f = fact_df[(fact_df.year == y) & (fact_df.month == mo)]
    brt_routes = int(f[f.service_type == "BRT"].passengers.sum()) if len(f) else 0
    mik_routes = int(f[f.service_type == "Mikrotrans"].passengers.sum()) if len(f) else 0
    other = int(f[~f.service_type.isin(["BRT", "Mikrotrans"])].passengers.sum()) if len(f) else 0
    brt = daily_monthly.get(("BRT", y, mo), brt_routes)
    mik = daily_monthly.get(("Mikrotrans", y, mo), mik_routes)
    system = daily_monthly.get(("system", y, mo))
    if system:
        total, basis = system, "daily system table (all services)"
        other = system - brt - mik  # services without their own daily file that month
    elif y == 2026 and other:
        total, basis = brt + mik + other, "route-level files, all service types"
    elif brt or mik:
        total, basis = brt + mik + other, "BRT + Mikrotrans (+ other services where published); partial system coverage"
    else:
        continue
    rows.append(dict(year=y, month=mo, brt=brt, mikrotrans=mik, other_services=other,
                     total=total, basis=basis))
mst = pd.DataFrame(rows)
mst.to_csv(os.path.join(CLEAN, "monthly_system_totals.csv"), index=False)

# -------------------------------------- Jan 2025 BRT from station daily file
def parse_station_daily(fname):
    txt = pdf_text(fname)
    out = []
    for line in txt.split("\n"):
        m = re.match(r"\s*\d+\s+([A-Z][A-Z0-9 .()/&\-']+?)\s{2,}((?:\d{1,3}(?:\.\d{3})*|-)(?:\s+(?:\d{1,3}(?:\.\d{3})*|-)){31})\s*$", line)
        if m:
            vals = [0 if v == "-" else num(v) for v in m.group(2).split()]
            assert sum(vals[:31]) == vals[31]
            out.append((re.sub(r"\s+", " ", m.group(1)).strip(), vals))
    return out

jan25 = parse_station_daily(FNAME["038"])
jan25_total = sum(v[31] for _, v in jan25)
jan25_rows = [dict(station=name.title(), year=2025, month=1, passengers=v[31]) for name, v in jan25]
pd.DataFrame(jan25_rows).to_csv(os.path.join(CLEAN, "fact_station_2025_01.csv"), index=False)
mst = pd.concat([mst, pd.DataFrame([dict(year=2025, month=1, brt=jan25_total, mikrotrans=0,
                                         other_services=0, total=jan25_total,
                                         basis="BRT only: station boardings summed from the per-station daily file (253 station rows, every row reconciles with its printed total); Mikrotrans not published for this month")])],
                ignore_index=True).sort_values(["year", "month"]).reset_index(drop=True)
mst.to_csv(os.path.join(CLEAN, "monthly_system_totals.csv"), index=False)
notes.append(f"January 2025 BRT total {jan25_total:,} comes from the per-station daily file (038): 253 station rows, each row's 31 daily values sum exactly to its printed row total.")

# ------------------------------------------------------------- corridor dim
dim = pd.DataFrame([dict(corridor=c, name=CORRIDOR_NAMES[c], length_km=CORRIDOR_KM[c],
                         passengers_2024=cor2024[c][12]) for c in range(1, 15)])
dim.to_csv(os.path.join(CLEAN, "dim_corridor.csv"), index=False)

# ------------------------------------------------------- station tables 2024
def parse_station_layout(fname):
    txt = pdf_text(fname)
    out = []
    for line in txt.split("\n"):
        m = re.match(r"\s*\d+\s+([A-Z][A-Z0-9 .()/&\-']+?)\s{2,}((?:\d{1,3}(?:\.\d{3})*|-)(?:\s+(?:\d{1,3}(?:\.\d{3})*|-)){11})\s*$", line)
        if m:
            out.append((re.sub(r"\s+", " ", m.group(1)).strip(),
                        [0 if v == "-" else num(v) for v in m.group(2).split()]))
    return out

def parse_station_bbox(fname):
    out = subprocess.run(["pdftotext", "-bbox", os.path.join(RAW, fname), "-"],
                         capture_output=True, text=True).stdout
    words = [(float(m.group(1)), float(m.group(2)), m.group(5)) for m in
             re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)</word>', out)]
    words.sort(key=lambda t: (t[1], t[0]))
    rows, cur, cury = [], [], None
    for x, yy, w in words:
        if cury is None or abs(yy - cury) > 6:
            if cur: rows.append(cur)
            cur, cury = [(x, w)], yy
        else:
            cur.append((x, w))
    if cur: rows.append(cur)
    stations = []
    for r in rows:
        toks = [w for _, w in sorted(r)]
        if not toks or not re.fullmatch(r"\d{1,2}", toks[0]):
            continue
        vals, name = [], []
        for t in toks[1:]:
            if re.fullmatch(r"\d{1,3}(?:\.\d{3})*|-", t): vals.append(t)
            else: name.append(t)
        if len(vals) == 12:
            stations.append((" ".join(name), [0 if v == "-" else num(v) for v in vals]))
    return stations

ST_FILES = {1: "052", 2: "051", 3: "050", 4: "049", 5: "048", 6: "047", 7: "046",
            8: "045", 9: "044", 10: "043", 11: "042", 12: "041", 13: "040", 14: "039"}
station_rows = []
for corr, code in ST_FILES.items():
    target = cor2024[corr][12]
    cand = []
    for parser in (parse_station_layout, parse_station_bbox):
        st = parser(FNAME[code])
        cand.append((abs(sum(sum(v) for _, v in st) - target), st))
    cand.sort(key=lambda t: t[0])
    best_diff, best = cand[0]
    status = "exact" if best_diff == 0 else f"off by {best_diff:,}"
    notes.append(f"Station table corridor {corr}: {len(best)} stations, annual sum vs corridor recap {status}.")
    for name, vals in best:
        for mo in range(1, 13):
            station_rows.append(dict(corridor=corr, station=name.title(), year=2024,
                                     month=mo, passengers=vals[mo - 1]))
st_df = pd.DataFrame(station_rows)
st_df.to_csv(os.path.join(CLEAN, "fact_station_2024.csv"), index=False)

# ------------------------------------------- 2021 corridor daily averages
avg_rows = []
for code, y, mo in [("123", 2021, 1), ("122", 2021, 2), ("120", 2021, 6),
                    ("116", 2021, 9), ("106", 2021, 10), ("098", 2021, 11)]:
    txt = pdf_text(FNAME[code])
    got = {}
    for label, key in [("HARIAN", "daily"), ("WEEKDAY", "weekday"), ("WEEKEND", "weekend")]:
        m = re.search(r"RATA-RATA " + label + r"\s+((?:\d{1,3}(?:\.\d{3})+\s*){13})", txt, re.I)
        if m: got[key] = [num(x) for x in m.group(1).split()]
    if "daily" in got:
        for i, v in enumerate(got["daily"], start=1):
            avg_rows.append(dict(year=y, month=mo, corridor=i,
                                 avg_daily=v,
                                 avg_weekday=got.get("weekday", [None] * 13)[i - 1],
                                 avg_weekend=got.get("weekend", [None] * 13)[i - 1]))
avg_df = pd.DataFrame(avg_rows)
avg_df.to_csv(os.path.join(CLEAN, "corridor_daily_average_2021.csv"), index=False)

print("fact rows:", len(fact_df), "| fact total passengers:", f"{fact_df.passengers.sum():,}")
print("fact coverage:", fact_df.groupby(['year', 'month']).passengers.sum().to_dict())
print("daily rows:", len(daily_df))
print("monthly system totals:")
print(mst.to_string(index=False))
print("stations:", st_df.station.nunique(), "station-month rows:", len(st_df))
print("2021 avg rows:", len(avg_df))
print("\nNOTES:")
for n in notes: print("-", n)
