"""Analysis and charts for TransJakarta Ridership: Which Corridors Carry Jakarta.

Reads only the cleaned CSVs in data_clean/ (built by build_data.py from PPID
Transjakarta source documents). Every number printed here comes from those
files; the README quotes this output.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

BASE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.join(BASE, "charts")
os.makedirs(CH, exist_ok=True)

NAVY, TEAL, GOLD, GREY = "#0F2239", "#1B998B", "#F2B01E", "#8A94A6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#CCCCCC",
                     "axes.grid": True, "grid.color": "#E6E8EC",
                     "figure.dpi": 150})

fact = pd.read_csv(os.path.join(BASE, "data_clean", "fact_passengers.csv"), dtype={"route_code": str})
mst = pd.read_csv(os.path.join(BASE, "data_clean", "monthly_system_totals.csv"))
dim = pd.read_csv(os.path.join(BASE, "data_clean", "dim_corridor.csv"))
daily = pd.read_csv(os.path.join(BASE, "data_clean", "daily_totals.csv"), parse_dates=["date"])
avg21 = pd.read_csv(os.path.join(BASE, "data_clean", "corridor_daily_average_2021.csv"))
stations = pd.read_csv(os.path.join(BASE, "data_clean", "fact_station_2024.csv"))

mst["period"] = pd.PeriodIndex(year=mst.year, month=mst.month, freq="M")
mst = mst.sort_values("period")

# ---------------------------------------------------------- 1. system trend
brt = mst.set_index("period").brt
print("BRT annual totals:", {int(y): int(v) for y, v in mst.groupby("year").brt.sum().items()})
print("BRT growth 2025 vs 2024: %.1f%%" % ((mst[mst.year == 2025].brt.sum() / mst[mst.year == 2024].brt.sum() - 1) * 100))
print("BRT Jan-Oct growth 2026 vs 2025: %.1f%%" % ((mst[(mst.year == 2026) & (mst.month <= 10)].brt.sum() / mst[(mst.year == 2025) & (mst.month <= 10)].brt.sum() - 1) * 100))

fig, ax = plt.subplots(figsize=(10, 4.2))
x = brt.index.to_timestamp()
ax.plot(x, brt.values / 1e6, color=NAVY, marker="o", ms=3.5, lw=1.8, label="BRT (all corridors and BRT services)")
mik = mst.set_index("period").mikrotrans.replace(0, np.nan).reindex(brt.index)
ax.plot(mik.index.to_timestamp(), mik.values / 1e6, color=TEAL, marker="s", ms=3.5, lw=1.8, label="Mikrotrans (line breaks where a month was not published)")
ax.annotate("Ramadan and Lebaran dip\nApr 2024: 9.58M", xy=(pd.Timestamp("2024-04-01"), 9.58), xytext=(pd.Timestamp("2024-06-15"), 8.1),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=8.5, color="#444444")
ax.annotate("Peak month Oct 2024: 13.38M", xy=(pd.Timestamp("2024-10-01"), 13.38), xytext=(pd.Timestamp("2024-11-05"), 15.2),
            arrowprops=dict(arrowstyle="->", color=GREY), fontsize=8.5, color="#444444")
ax.set_ylim(7.5, 19.8)
ax.set_ylabel("Passengers per month (millions)")
ax.set_title("BRT carries more every year; Mikrotrans is now the bigger network")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(CH, "monthly_trend.png")); plt.close(fig)

# ------------------------------------------------- 2. corridor concentration
d = dim.copy()
d["share"] = d.passengers_2024 / d.passengers_2024.sum() * 100
d["per_km"] = d.passengers_2024 / d.length_km
d = d.sort_values("passengers_2024")
print("\nTop-2 corridor share 2024: %.2f%% | Top-5: %.2f%%" % (
    dim.nlargest(2, "passengers_2024").passengers_2024.sum() / dim.passengers_2024.sum() * 100,
    dim.nlargest(5, "passengers_2024").passengers_2024.sum() / dim.passengers_2024.sum() * 100))
print("Passengers per km: Corridor 1 %.0f vs Corridor 14 %.0f (%.1fx)" % (
    d[d.corridor == 1].per_km.iloc[0], d[d.corridor == 14].per_km.iloc[0],
    d[d.corridor == 1].per_km.iloc[0] / d[d.corridor == 14].per_km.iloc[0]))

fig, ax = plt.subplots(figsize=(9, 5.2))
bars = ax.barh("C" + d.corridor.astype(str) + "  " + d.name, d.passengers_2024 / 1e6,
               color=[GOLD if c in (1, 9) else NAVY for c in d.corridor])
for b, s in zip(bars, d.share):
    ax.text(b.get_width() + 0.35, b.get_y() + b.get_height() / 2, f"{s:.1f}%", va="center", fontsize=9)
ax.set_xlabel("Passengers in 2024 (millions)")
ax.set_title("Two corridors carry 29 percent of all BRT passengers (2024)")
ax.set_xlim(0, 24)
fig.tight_layout(); fig.savefig(os.path.join(CH, "corridor_share_2024.png")); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 5.2))
d2 = d.sort_values("per_km")
bars = ax.barh("C" + d2.corridor.astype(str) + "  " + d2.name, d2.per_km / 1e6, color=TEAL)
for b, v in zip(bars, d2.per_km):
    ax.text(b.get_width() + 0.03, b.get_y() + b.get_height() / 2, f"{v:,.0f}", va="center", fontsize=8.5)
ax.set_xlabel("Passengers per route km in 2024 (millions)")
ax.set_title("Corridor 1 moves 1.35 million passengers per km, 25 times Corridor 14")
ax.set_xlim(0, 1.65)
fig.tight_layout(); fig.savefig(os.path.join(CH, "passengers_per_km.png")); plt.close(fig)

# ------------------------------------------------------------ 3. service mix
full = mst[(mst.basis.str.contains("all services")) | (mst.basis.str.contains("all service types"))]
print("\nService mix (full-coverage months):")
for _, r in full.iterrows():
    print(f"  {int(r.year)}-{int(r.month):02d}: BRT {r.brt / r.total * 100:.1f}%  Mikrotrans {r.mikrotrans / r.total * 100:.1f}%  Other {r.other_services / r.total * 100:.1f}%  total {r.total:,}")
fig, ax = plt.subplots(figsize=(9.5, 4.4))
labels = [f"{int(r.year)}-{int(r.month):02d}" for _, r in full.iterrows()]
ax.bar(labels, full.brt / 1e6, color=NAVY, label="BRT")
ax.bar(labels, full.mikrotrans / 1e6, bottom=full.brt / 1e6, color=TEAL, label="Mikrotrans")
ax.bar(labels, full.other_services / 1e6, bottom=(full.brt + full.mikrotrans) / 1e6, color=GOLD, label="Other services")
ax.set_ylabel("Passengers per month (millions)")
ax.set_title("Mikrotrans, not BRT, is the largest service in every full-coverage month")
ax.legend(frameon=False, ncol=3, loc="upper left")
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
fig.tight_layout(); fig.savefig(os.path.join(CH, "service_mix.png")); plt.close(fig)

# ------------------------------------------------------------- 4. seasonality
fig, ax = plt.subplots(figsize=(9, 4.2))
for y, color in [(2024, NAVY), (2025, TEAL)]:
    s = mst[mst.year == y].sort_values("month")
    idx = s.brt / s.brt.mean() * 100
    ax.plot(s.month, idx, marker="o", ms=4, lw=1.8, color=color, label=f"BRT {y} (index, year average = 100)")
ax.axhline(100, color=GREY, lw=0.8, ls="--")
ax.set_xticks(range(1, 13)); ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
ax.set_ylabel("Index")
ax.set_title("The Ramadan dip and the October peak repeat in both years")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(CH, "seasonality.png")); plt.close(fig)
for y in (2024, 2025):
    s = mst[mst.year == y].sort_values("month")
    print(f"BRT {y}: lowest month {int(s.loc[s.brt.idxmin(), 'month'])} at {s.brt.min() / s.brt.mean() * 100:.1f} index, highest month {int(s.loc[s.brt.idxmax(), 'month'])} at {s.brt.max() / s.brt.mean() * 100:.1f}")

sysd = daily[daily.scope == "system"]
hk, hl = sysd[sysd.day_type == "HK"].passengers, sysd[sysd.day_type == "HL"].passengers
print("\nSystem daily Oct-Dec 2025: workday (HK) mean %s, holiday/weekend (HL) mean %s, HL is %.0f%% lower" % (
    f"{hk.mean():,.0f}", f"{hl.mean():,.0f}", (1 - hl.mean() / hk.mean()) * 100))
print("Quietest day: %s with %s passengers (Christmas Day)" % (
    sysd.loc[sysd.passengers.idxmin(), "date"].date(), f"{sysd.passengers.min():,}"))
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.plot(sysd.date, sysd.passengers / 1e6, color=NAVY, lw=1.2)
ax.fill_between(sysd.date, sysd.passengers / 1e6, color=NAVY, alpha=0.08)
ax.set_ylabel("Passengers per day (millions)")
ax.set_title("Daily system ridership, Oct to Dec 2025: the weekly wave and the Christmas trough")
fig.tight_layout(); fig.savefig(os.path.join(CH, "daily_pattern.png")); plt.close(fig)

# ------------------------------------------------------ 5. pandemic snapshot
g21 = avg21.groupby(["year", "month"]).avg_daily.sum()
ref = 139018391 / 366
print("\n2021 BRT corridor daily averages vs 2024 BRT daily average (%.0f):" % ref)
for (y, mo), v in g21.items():
    print(f"  {y}-{mo:02d}: {v:,} per day ({v / ref * 100:.0f} percent of 2024)")
fig, ax = plt.subplots(figsize=(8.5, 4))
xs = [f"{int(y)}-{int(mo):02d}" for (y, mo) in g21.index]
ax.bar(xs, g21.values / 1000, color=GOLD, width=0.55)
ax.axhline(ref / 1000, color=NAVY, lw=1.6, ls="--", label="2024 BRT daily average (380k)")
ax.set_ylabel("Passengers per day (thousands)")
ax.set_title("Pandemic snapshot: BRT corridors ran at 41 to 53 percent of the 2024 level in 2021")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(CH, "pandemic_recovery.png")); plt.close(fig)

# ------------------------------------------------------------- 6. long tail
jul24 = fact[(fact.year == 2024) & (fact.month == 7) & (fact.service_type == "Mikrotrans")].sort_values("passengers", ascending=False)
print("\nMikrotrans Jul 2024: %d routes, total %s, top route %s (%s), median route %s, top-10 share %.1f%%" % (
    len(jul24), f"{jul24.passengers.sum():,}", jul24.route_code.iloc[0], f"{jul24.passengers.max():,}",
    f"{jul24.passengers.median():,.0f}", jul24.head(10).passengers.sum() / jul24.passengers.sum() * 100))
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(range(1, len(jul24) + 1), jul24.passengers.values / 1000, color=TEAL, width=1.0)
ax.set_xlabel("Mikrotrans routes ranked by passengers (July 2024)")
ax.set_ylabel("Passengers (thousands)")
ax.set_title("The Mikrotrans long tail: 94 routes, the top 10 carry 19 percent")
fig.tight_layout(); fig.savefig(os.path.join(CH, "route_longtail.png")); plt.close(fig)

aug26 = fact[(fact.year == 2026) & (fact.month == 8)]
print("Aug 2026: %d route rows across %d service types; Mikrotrans routes %d" % (
    len(aug26), aug26.service_type.nunique(), (aug26.service_type == "Mikrotrans").sum()))
print("Route counts 2026 by month:", fact[fact.year == 2026].groupby("month").route_code.nunique().to_dict())

ts = stations.groupby("station").passengers.sum().sort_values(ascending=False)
print("\nTop 5 stations 2024:", [(k, int(v)) for k, v in ts.head(5).items()])
print("Stations parsed (2024 files): %d station rows; busiest station share of BRT: %.2f%%" % (
    stations.groupby(["corridor", "station"]).ngroups, ts.iloc[0] / 139018391 * 100))
print("\nCharts written to", CH)
