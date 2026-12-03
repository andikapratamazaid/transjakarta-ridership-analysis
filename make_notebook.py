"""Generate notebook.ipynb (the canonical analysis notebook).

The code cells mirror analysis.py, which was executed against the cleaned
data in this VM. The notebook itself is verified by extracting its code
cells and running them end to end (see verify step in the build log).
"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
               "language_info": {"name": "python", "version": "3"}}

md = lambda s: nbf.v4.new_markdown_cell(s)
code = lambda s: nbf.v4.new_code_cell(s)

nb.cells = [
md("""# TransJakarta Ridership: Which Corridors Carry Jakarta

**Question.** TransJakarta is one of the largest bus systems in the world, but its published numbers are scattered across hundreds of separate PPID disclosure documents. This notebook assembles them into one dataset and asks: how much does Jakarta actually ride, which corridors and services carry the load, and how did the system come back from the pandemic?

**Data.** All figures come from official PT Transportasi Jakarta documents published through its PPID public-information channel (https://ppid.transjakarta.co.id/informasi/setiap-saat), downloaded on 3 December 2026. `build_data.py` extracts them into `data_clean/` and only accepts a table when its row sums reproduce the totals printed in the source document. Corridor lengths are from the TransJakarta article on Wikipedia. See the README for the full audit, including where sources disagree."""),
code("""import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

NAVY, TEAL, GOLD, GREY = "#0F2239", "#1B998B", "#F2B01E", "#8A94A6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#CCCCCC",
                     "axes.grid": True, "grid.color": "#E6E8EC", "figure.dpi": 110})

fact = pd.read_csv("data_clean/fact_passengers.csv", dtype={"route_code": str})
mst = pd.read_csv("data_clean/monthly_system_totals.csv")
dim = pd.read_csv("data_clean/dim_corridor.csv")
daily = pd.read_csv("data_clean/daily_totals.csv", parse_dates=["date"])
avg21 = pd.read_csv("data_clean/corridor_daily_average_2021.csv")
stations = pd.read_csv("data_clean/fact_station_2024.csv")

mst["period"] = pd.PeriodIndex(year=mst.year, month=mst.month, freq="M")
mst = mst.sort_values("period")
print("fact rows:", len(fact), "| passengers in fact table:", f"{fact.passengers.sum():,}")
print("monthly totals coverage:", mst.period.min(), "to", mst.period.max())"""),
md("""## 1. System trend: BRT grows every year, and Mikrotrans quietly became the bigger network

BRT monthly totals are complete from January 2024 to October 2026 (January 2025 comes from summing the per-station daily file, see the audit section). Mikrotrans monthly files were not published for August 2024 to May 2025, so that line has an honest gap."""),
code("""brt = mst.set_index("period").brt
tot = mst.groupby("year").brt.sum()
print("BRT annual totals:", {int(y): int(v) for y, v in tot.items()})
print("BRT growth 2025 vs 2024: %.1f%%" % ((tot[2025] / tot[2024] - 1) * 100))
print("BRT Jan-Oct growth 2026 vs 2025: %.1f%%" % (
    (mst[(mst.year == 2026) & (mst.month <= 10)].brt.sum() /
     mst[(mst.year == 2025) & (mst.month <= 10)].brt.sum() - 1) * 100))

fig, ax = plt.subplots(figsize=(10, 4.2))
ax.plot(brt.index.to_timestamp(), brt.values / 1e6, color=NAVY, marker="o", ms=3.5, lw=1.8,
        label="BRT (all corridors and BRT services)")
mik = mst.set_index("period").mikrotrans.replace(0, np.nan).reindex(brt.index)
ax.plot(mik.index.to_timestamp(), mik.values / 1e6, color=TEAL, marker="s", ms=3.5, lw=1.8,
        label="Mikrotrans (line breaks where a month was not published)")
ax.annotate("Ramadan and Lebaran dip\\nApr 2024: 9.58M", xy=(pd.Timestamp("2024-04-01"), 9.58),
            xytext=(pd.Timestamp("2024-06-15"), 8.1),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=8.5, color="#444444")
ax.annotate("Peak month Oct 2024: 13.38M", xy=(pd.Timestamp("2024-10-01"), 13.38),
            xytext=(pd.Timestamp("2024-11-05"), 15.2),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=8.5, color="#444444")
ax.set_ylim(7.5, 19.8)
ax.set_ylabel("Passengers per month (millions)")
ax.set_title("BRT carries more every year; Mikrotrans is now the bigger network")
ax.legend(frameon=False, loc="lower right")
plt.show()"""),
md("""## 2. Corridor concentration: two corridors carry 29 percent of BRT

The 2024 corridor recap is the most reliable table in the whole corpus: every corridor row sums exactly to its printed total, and the 14 station tables reconcile with it to the passenger (see audit)."""),
code("""d = dim.copy()
d["share_pct"] = d.passengers_2024 / d.passengers_2024.sum() * 100
d["passengers_per_km"] = d.passengers_2024 / d.length_km
print(d.sort_values("passengers_2024", ascending=False)
      [["corridor", "name", "length_km", "passengers_2024", "share_pct", "passengers_per_km"]]
      .to_string(index=False))
top2 = dim.nlargest(2, "passengers_2024").passengers_2024.sum() / dim.passengers_2024.sum() * 100
top5 = dim.nlargest(5, "passengers_2024").passengers_2024.sum() / dim.passengers_2024.sum() * 100
print(f"\\nTop-2 share: {top2:.2f}% | Top-5 share: {top5:.2f}%")

ds = d.sort_values("passengers_2024")
fig, ax = plt.subplots(figsize=(9, 5.2))
bars = ax.barh("C" + ds.corridor.astype(str) + "  " + ds.name, ds.passengers_2024 / 1e6,
               color=[GOLD if c in (1, 9) else NAVY for c in ds.corridor])
for b, s in zip(bars, ds.share_pct):
    ax.text(b.get_width() + 0.35, b.get_y() + b.get_height() / 2, f"{s:.1f}%", va="center", fontsize=9)
ax.set_xlabel("Passengers in 2024 (millions)")
ax.set_title("Two corridors carry 29 percent of all BRT passengers (2024)")
ax.set_xlim(0, 24)
plt.show()"""),
code("""d2 = d.sort_values("passengers_per_km")
fig, ax = plt.subplots(figsize=(9, 5.2))
bars = ax.barh("C" + d2.corridor.astype(str) + "  " + d2.name, d2.passengers_per_km / 1e6, color=TEAL)
for b, v in zip(bars, d2.passengers_per_km):
    ax.text(b.get_width() + 0.03, b.get_y() + b.get_height() / 2, f"{v:,.0f}", va="center", fontsize=8.5)
ax.set_xlabel("Passengers per route km in 2024 (millions)")
ax.set_title("Corridor 1 moves 1.35 million passengers per km, 25 times Corridor 14")
ax.set_xlim(0, 1.65)
plt.show()
print("Corridor 14 opened in 2023 and serves the Jakarta International Stadium area;")
print("its low base is a new-corridor effect, not a data error (station table reconciles exactly).")"""),
md("""## 3. Service mix: the feeder network outgrew the trunk

For the ten months where PPID published every service type (Oct-Dec 2025 and Feb-Aug 2026), Mikrotrans feeders carry more passengers than the BRT trunk itself, and roughly a fifth of all trips use the other services (Angkutan Umum Integrasi, Transjabodetabek, Rusun, and smaller services)."""),
code("""full = mst[(mst.basis.str.contains("all services")) | (mst.basis.str.contains("all service types"))]
for _, r in full.iterrows():
    print(f"{int(r.year)}-{int(r.month):02d}: BRT {r.brt / r.total * 100:.1f}%  "
          f"Mikrotrans {r.mikrotrans / r.total * 100:.1f}%  Other {r.other_services / r.total * 100:.1f}%  "
          f"total {r.total:,}")

fig, ax = plt.subplots(figsize=(9.5, 4.4))
labels = [f"{int(r.year)}-{int(r.month):02d}" for _, r in full.iterrows()]
ax.bar(labels, full.brt / 1e6, color=NAVY, label="BRT")
ax.bar(labels, full.mikrotrans / 1e6, bottom=full.brt / 1e6, color=TEAL, label="Mikrotrans")
ax.bar(labels, full.other_services / 1e6, bottom=(full.brt + full.mikrotrans) / 1e6, color=GOLD, label="Other services")
ax.set_ylabel("Passengers per month (millions)")
ax.set_title("Mikrotrans, not BRT, is the largest service in every full-coverage month")
ax.legend(frameon=False, ncol=3, loc="upper left")
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
plt.show()"""),
md("""## 4. Seasonality: the Ramadan dip, the October peak, and the weekly wave

The pattern repeats in both full years: BRT bottoms out in the Ramadan and Lebaran month (April 2024 at index 82.7, March 2025 at 86.2) and peaks in October (115.5 and 114.3). At daily resolution the system breathes weekly: holidays and weekends (flagged HL in the source files) average 34 percent below workdays (HK), and the quietest day in the daily data is Christmas Day 2025."""),
code("""fig, ax = plt.subplots(figsize=(9, 4.2))
for y, color in [(2024, NAVY), (2025, TEAL)]:
    s = mst[mst.year == y].sort_values("month")
    ax.plot(s.month, s.brt / s.brt.mean() * 100, marker="o", ms=4, lw=1.8, color=color,
            label=f"BRT {y} (index, year average = 100)")
    print(f"BRT {y}: lowest month {int(s.loc[s.brt.idxmin(), 'month'])} "
          f"at {s.brt.min() / s.brt.mean() * 100:.1f} index, highest month "
          f"{int(s.loc[s.brt.idxmax(), 'month'])} at {s.brt.max() / s.brt.mean() * 100:.1f}")
ax.axhline(100, color=GREY, lw=0.8, ls="--")
ax.set_xticks(range(1, 13))
ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
ax.set_ylabel("Index")
ax.set_title("The Ramadan dip and the October peak repeat in both years")
ax.legend(frameon=False)
plt.show()

sysd = daily[daily.scope == "system"]
hk, hl = sysd[sysd.day_type == "HK"].passengers, sysd[sysd.day_type == "HL"].passengers
print("System daily Oct-Dec 2025: HK mean %s, HL mean %s (HL %.0f%% lower)" % (
    f"{hk.mean():,.0f}", f"{hl.mean():,.0f}", (1 - hl.mean() / hk.mean()) * 100))
print("Quietest day:", sysd.loc[sysd.passengers.idxmin(), "date"].date(),
      f"{sysd.passengers.min():,} passengers")
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.plot(sysd.date, sysd.passengers / 1e6, color=NAVY, lw=1.2)
ax.fill_between(sysd.date, sysd.passengers / 1e6, color=NAVY, alpha=0.08)
ax.set_ylabel("Passengers per day (millions)")
ax.set_title("Daily system ridership, Oct to Dec 2025: the weekly wave and the Christmas trough")
plt.show()"""),
md("""## 5. Pandemic snapshot: 2021 corridors ran at half the 2024 level, and weekends beat weekdays

PPID published corridor daily averages (not monthly totals) for four months of 2021. Summed across the 13 corridors that existed then, BRT carried 155,749 passengers per day in January 2021, 41 percent of the 2024 daily average, recovering to 53 percent by November 2021. Transjakarta's own press release put the mid-2020 trough at 83,529 passengers per day across all services, a 91 percent drop. One oddity worth keeping: in June 2021 the published weekend averages are higher than weekday averages on most corridors, the reverse of the normal pattern, consistent with office closures during the Delta-wave restrictions."""),
code("""g21 = avg21.groupby(["year", "month"]).avg_daily.sum()
ref = 139018391 / 366
for (y, mo), v in g21.items():
    print(f"{y}-{mo:02d}: {v:,} per day ({v / ref * 100:.0f} percent of the 2024 BRT daily average)")
fig, ax = plt.subplots(figsize=(8.5, 4))
ax.bar([f"{int(y)}-{int(mo):02d}" for (y, mo) in g21.index], g21.values / 1000, color=GOLD, width=0.55)
ax.axhline(ref / 1000, color=NAVY, lw=1.6, ls="--", label="2024 BRT daily average (380k)")
ax.set_ylabel("Passengers per day (thousands)")
ax.set_title("Pandemic snapshot: BRT corridors ran at 41 to 53 percent of the 2024 level in 2021")
ax.legend(frameon=False)
plt.show()

jun = avg21[(avg21.year == 2021) & (avg21.month == 6)]
print("Jun 2021 corridors where weekend average exceeds weekday average:",
      int((jun.avg_weekend > jun.avg_weekday).sum()), "of", len(jun))"""),
md("""## 6. The long tail: hundreds of small routes, a few giant stations

Route-level months show the system's shape: 94 Mikrotrans routes in mid-2024 (100 by August 2026), 214 to 236 route rows across all services in the full 2026 files. The tail is flat, not dominated: the top 10 Mikrotrans routes carry only 19 percent. At station level, the single busiest station (Petukangan, Corridor 13) accounts for 1.74 percent of BRT boardings."""),
code("""jul24 = fact[(fact.year == 2024) & (fact.month == 7) & (fact.service_type == "Mikrotrans")].sort_values("passengers", ascending=False)
print("Mikrotrans Jul 2024: %d routes, total %s, top route %s (%s), median %s, top-10 share %.1f%%" % (
    len(jul24), f"{jul24.passengers.sum():,}", jul24.route_code.iloc[0], f"{jul24.passengers.max():,}",
    f"{jul24.passengers.median():,.0f}", jul24.head(10).passengers.sum() / jul24.passengers.sum() * 100))
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(range(1, len(jul24) + 1), jul24.passengers.values / 1000, color=TEAL, width=1.0)
ax.set_xlabel("Mikrotrans routes ranked by passengers (July 2024)")
ax.set_ylabel("Passengers (thousands)")
ax.set_title("The Mikrotrans long tail: 94 routes, the top 10 carry 19 percent")
plt.show()

ts = stations.groupby("station").passengers.sum().sort_values(ascending=False)
print("Top 5 stations 2024:")
print(ts.head(5).to_string())
print("Busiest station share of BRT 2024: %.2f%%" % (ts.iloc[0] / 139018391 * 100))"""),
md("""## 7. Data audit (computed checks)

The build only accepted tables that reconcile with totals printed in the source documents. The checks that can be re-run from the cleaned CSVs:"""),
code("""chk = stations.groupby("corridor").passengers.sum().rename("station_sum")
ref = dim.set_index("corridor").passengers_2024.rename("corridor_recap")
audit = pd.concat([chk, ref], axis=1)
audit["difference"] = audit.station_sum - audit.corridor_recap
print(audit.to_string())
print("\\nAll 14 station tables reconcile exactly with the corridor recap:", bool((audit.difference == 0).all()))
print("BRT 2024 from monthly totals:", f"{mst[mst.year == 2024].brt.sum():,}",
      "vs PPID recap total incl. Mobile Apps row: 139,047,173 (corridors only: 139,018,391)")"""),
md("""### Audit notes that cannot be recomputed from the CSVs (from the build log)

- The monthly BRT chart PDFs for 2024 disagree slightly with the annual corridor recap used here: January 2024 Corridor 1 is 1,704,210 in the chart and 1,704,217 in the recap; Corridor 3 differs by 4,436 and Corridor 6 by 3,335. The recap is used because all of its rows and columns sum exactly.
- The file titled "Mikrotrans daily, March 2025" in the PPID index actually contains BRT Route 1 daily data (identical numbers to the Route 1 section of the BRT per-route file). It was excluded; March 2025 Mikrotrans is treated as not published.
- BRT per-route files cover only the 14 corridor routes. In April 2025 they sum to 11,007,173 against a BRT daily-table total of 11,515,690 (a 4.4 percent gap, the non-corridor BRT services). In January 2026 the gap is only 574 passengers.
- Mikrotrans route names wrap across two lines in the 2024 PDFs; 9 route codes appeared with a full name in one month and a fragment in another. The canonical name per code is the longest variant. Counts and totals are unaffected.
- The April 2024 Mikrotrans route file is an image-only PDF and could not be extracted. September and October 2021 corridor-average tables are also image-only; only the four text-based months are used.
- External check: BPS (Statistik Transportasi DKI Jakarta 2023) reports 284.92 million passengers across all Transjakarta services in 2023 and a 6.76 percent share for Corridor 1. This dataset starts in 2024. For 2024, BRT is fully counted at 139.0 million and Mikrotrans annualises to about 163 million from its three published months; if the other services held their 2025-26 share of about 19 percent, the implied 2024 system total is roughly 375 to 390 million, a plausible growth path from the BPS 2023 base. The same arithmetic makes the 413 million full-year 2025 figure quoted in press coverage look low: the PPID daily system tables for Oct-Dec 2025 alone average 38.5 million per month. The press figure appears to use a narrower counting basis; the difference is stated, not resolved."""),
]

nbf.write(nb, "notebook.ipynb")
print("notebook.ipynb written with", len(nb.cells), "cells")
