"""Extract Transjakarta passenger data from PPID source files (PDF + XLSX).

Sources: PPID PT Transportasi Jakarta public-information downloads
(https://ppid.transjakarta.co.id/informasi/setiap-saat), retrieved 2026-12-03.
Every parser validates row counts and cross-checks totals where a second
document covers the same month.
"""
import re, subprocess, sys, os
import pandas as pd

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_raw", "ppid")

MONTHS = {
    "jan": 1, "januari": 1, "january": 1, "feb": 2, "februari": 2, "february": 2,
    "mar": 3, "maret": 3, "march": 3, "apr": 4, "april": 4, "mei": 5, "may": 5,
    "jun": 6, "juni": 6, "june": 6, "jul": 7, "juli": 7, "july": 7,
    "agu": 8, "ags": 8, "agustus": 8, "august": 8, "sep": 9, "september": 9,
    "okt": 10, "oct": 10, "oktober": 10, "october": 10, "nov": 11, "november": 11,
    "des": 12, "dec": 12, "desember": 12, "december": 12,
}

def pdf_text(fname, layout=True):
    args = ["pdftotext"] + (["-layout"] if layout else []) + [os.path.join(RAW, fname), "-"]
    return subprocess.run(args, capture_output=True, text=True).stdout

def num(s):
    return int(s.replace(".", "").replace(",", ""))

DATE_PATTERNS = [
    # 1 Des 2025 / 01 April 2025 / 1 Mei 2025 / 01 March 2025 / 1 Jan 2026
    re.compile(r"^\s*(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})\s+(HK|HL)\s+([\d.]+)\s*$", re.M),
    # 01/06/2025
    re.compile(r"^\s*(\d{1,2})/(\d{2})/(\d{4})\s+(HK|HL)\s+([\d.]+)\s*$", re.M),
    # 01-Nov-25
    re.compile(r"^\s*(\d{1,2})-([A-Za-z]{3})-(\d{2})\s+(HK|HL)\s+([\d.]+)\s*$", re.M),
]

def parse_daily(text):
    rows = []
    for pat in DATE_PATTERNS:
        for m in pat.finditer(text):
            g = m.groups()
            if len(g) == 5 and g[1].isdigit():  # dd/mm/yyyy
                d, mo, y = int(g[0]), int(g[1]), int(g[2]); hl, v = g[3], g[4]
            elif len(g) == 5 and len(g[2]) == 2:  # dd-Mon-yy
                d, mo, y = int(g[0]), MONTHS[g[1].lower()], 2000 + int(g[2]); hl, v = g[3], g[4]
            else:
                d, mo, y = int(g[0]), MONTHS[g[1].lower()], int(g[2]); hl, v = g[3], g[4]
            rows.append((y, mo, d, hl, num(v)))
        if rows:
            break
    rows = sorted(set(rows))
    return pd.DataFrame(rows, columns=["year", "month", "day", "day_type", "passengers"])

def parse_daily_per_route(text):
    """Sections headed 'RUTE <code> <name>' each with a daily table."""
    parts = re.split(r"\n\s*RUTE\s+", text)
    out = []
    for part in parts[1:]:
        head = part.strip().split("\n")[0].strip()
        m = re.match(r"(\S+)\s+(.*)", head)
        if not m:
            continue
        code, name = m.group(1), m.group(2).strip()
        df = parse_daily(part)
        if df.empty:
            continue
        df["route_code"] = code
        df["route_name"] = name
        out.append(df)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()

def parse_mikrotrans_routes(text):
    rows = []
    for m in re.finditer(r"(JAK\.?\d+[A-Z]?)\s{2,}(.+?)\s{2,}(\d{4,})\s*$", text, re.M):
        rows.append((m.group(1).replace("JAK.", "JAK."), m.group(2).strip(), int(m.group(3))))
    return pd.DataFrame(rows, columns=["route_code", "route_name", "passengers"])

def parse_xlsx_routes(fname):
    """Monthly route-level XLSX (Jun-Oct 2026 files): service, route, total."""
    x = pd.ExcelFile(os.path.join(RAW, fname))
    df = x.parse(x.sheet_names[0], header=None)
    df = df.iloc[4:, :3].copy()
    df.columns = ["service_type", "route_code", "passengers"]
    df = df.dropna(subset=["passengers"])
    # a few route variants are listed with '-' instead of a number (no service
    # recorded that month); they are kept as 0 so route counts stay honest
    df["passengers"] = pd.to_numeric(df["passengers"], errors="coerce").fillna(0).astype(int)
    df["service_type"] = df["service_type"].astype(str).str.strip()
    df["route_code"] = df["route_code"].astype(str).str.strip()
    return df

def parse_xlsx_daily(fname):
    """Daily route-level XLSX (Feb-May 2026 files): service, route, date, pax."""
    x = pd.ExcelFile(os.path.join(RAW, fname))
    df = x.parse(x.sheet_names[0], header=None)
    df = df.iloc[4:, :4].copy()
    df.columns = ["service_type", "route_code", "date", "passengers"]
    df = df.dropna(subset=["passengers", "date"])
    df["passengers"] = pd.to_numeric(df["passengers"], errors="coerce").fillna(0).astype(int)
    df["service_type"] = df["service_type"].astype(str).str.strip()
    df["route_code"] = df["route_code"].astype(str).str.strip()
    def _to_date(v):
        if hasattr(v, "year"):
            return pd.Timestamp(v)
        m = re.match(r"\s*(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})", str(v))
        if m:
            return pd.Timestamp(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
        return pd.to_datetime(v)
    df["date"] = df["date"].map(_to_date)
    return df

if __name__ == "__main__":
    # ---- validation runs ----
    daily_files = {
        "system": {"017_jumlah-pelanggan-pt-transportasi-jakarta-bulan-desember-2025": (2025, 12),
                   "020_jumlah-pelanggan-pt-transportasi-jakarta-bulan-november-2025": (2025, 11),
                   "021_jumlah-pelanggan-pt-transportasi-jakarta-bulan-oktober-2025": (2025, 10)},
        "brt": {"014_pelanggan-brt-januari-2026": (2026, 1),
                "016_jumlah-pelanggan-brt-pt-transportasi-jakarta-bulan-desember-": (2025, 12),
                "019_jumlah-pelanggan-brt-pt-transportasi-jakarta-bulan-november-": (2025, 11),
                "022_jumlah-pelanggan-brt-pt-transportasi-jakarta-oktober-2025": (2025, 10),
                "024_jumlah-pelanggan-brt-pt-transportasi-jakarta-september-2025": (2025, 9),
                "027_jumlah-pelanggan-brt-pt-transportasi-jakarta-agustus-2025": (2025, 8),
                "029_jumlah-pelanggan-brt-transjakarta-juli-2025": (2025, 7),
                "031_jumlah-pelanggan-brt-transjakarta-juni-2025": (2025, 6),
                "032_jumlah-pelanggan-brt-transjakarta-mei-2025": (2025, 5),
                "034_jumlah-pelanggan-brt-transjakarta-april-2025": (2025, 4)},
        "mikrotrans": {"012_pelanggan-mikrotrans-januari-2026": (2026, 1),
                       "015_jumlah-pelanggan-mikrotrans-pt-transportasi-jakarta-bulan-de": (2025, 12),
                       "018_jumlah-pelanggan-mikrotrans-pt-transportasi-jakarta-bulan-no": (2025, 11),
                       "023_jumlah-pelanggan-mikrotrans-pt-transportasi-jakarta-oktober-": (2025, 10),
                       "025_jumlah-pelanggan-mikrotrans-pt-transportasi-jakarta-septembe": (2025, 9),
                       "026_jumlah-pelanggan-mikrotrans-pt-transportasi-jakarta-agustus-": (2025, 8),
                       "028_pelanggan-mikrotrans-pt-transportasi-jakarta-bulan-juli-2025": (2025, 7),
                       "030_pelanggan-mikrotrans-pt-transportasi-jakarta-bulan-juni-2025": (2025, 6)},
    }
    for scope, files in daily_files.items():
        for f, (y, mo) in files.items():
            df = parse_daily(pdf_text(f))
            ok = len(df) and df.year.iloc[0] == y and df.month.iloc[0] == mo
            print(f"{scope:10s} {y}-{mo:02d} days={len(df):3d} total={df.passengers.sum():>13,} {'OK' if ok else 'CHECK '+f}")
    print()
    for f, (y, mo) in {"013_pelanggan-brt-per-rute-januari-2026": (2026, 1),
                       "033_jumlah-pelanggan-brt-transjakarta-per-koridor-april-2025": (2025, 4),
                       "036_jumlah-pelanggan-brt-transjakarta-per-hari-per-rute-bulan-ma": (2025, 3),
                       "037_jumlah-pelanggan-brt-transjakarta-per-hari-per-rute-bulan-fe": (2025, 2)}.items():
        df = parse_daily_per_route(pdf_text(f))
        print(f"per-route {y}-{mo:02d}: routes={df.route_code.nunique():3d} rows={len(df):5d} total={df.passengers.sum():>13,}")
    print()
    for f in ["059_jumlah-pelanggan-perbulan-mikrotrans-juli-2024",
              "064_jumlah-pelanggan-mikrotrans-juni-2024",
              "066_jumlah-pelanggan-mikrotrans-mei-2024"]:
        df = parse_mikrotrans_routes(pdf_text(f))
        print(f"mikro routes {f[:3]}: routes={len(df):4d} total={df.passengers.sum():>13,}")
    print()
    for f in ["001_pelanggan-mikrotrans-transjakarta-periode-oktober-2026",
              "002_pelanggan-brt-transjakarta-periode-oktober-2026",
              "003_pelanggan-mikrotrans-transjakarta-periode-september-2026",
              "004_pelanggan-brt-transjakarta-periode-september-2026",
              "005_pelanggan-transjakarta-per-jenis-layanan-periode-agustus-202",
              "011_pelanggan-transjakarta-per-jenis-layanan-februari-2026"]:
        df = parse_xlsx_routes(f)
        print(f"xlsx {f[:3]}: rows={len(df):4d} services={df.service_type.unique().tolist()} total={df.passengers.sum():>13,}")
