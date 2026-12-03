# TransJakarta Ridership: Which Corridors Carry Jakarta

TransJakarta publishes its passenger numbers the way many public agencies do: hundreds of separate disclosure documents, one PDF or spreadsheet at a time, with no single dataset behind them. This project downloads 91 of those official documents, extracts every table that can be verified against its own printed totals, and assembles the first clean monthly picture of the system: 2,266 route-level rows covering 545.7 million passengers, a complete BRT monthly series from January 2024 to October 2026, daily tables for 21 service-months, and station-level detail for all of 2024.

The headline answer: the BRT trunk is not the biggest part of TransJakarta anymore. The Mikrotrans feeder network carries more passengers than BRT in every month where both are published, and inside BRT, two of the fourteen corridors carry 29 percent of all passengers.

## Key findings

**BRT keeps growing.** BRT carried 139,018,391 passengers in 2024 (139,047,173 including a small Mobile Apps row in the same official recap) and 156,403,998 in 2025, growth of 12.5 percent. January to October 2026 is up another 6.8 percent on the same months of 2025.

**Two corridors carry the trunk.** In 2024, Corridor 1 (Blok M to Kota) carried 20,861,793 passengers (15.0 percent of BRT) and Corridor 9 (Pinang Ranti to Pluit) carried 19,480,944 (14.0 percent). Together that is 29.0 percent; the top five corridors hold 55.3 percent. Per route kilometre the spread is wider: Corridor 1 moves 1,347,661 passengers per km against 54,190 on the newest corridor, Corridor 14 to the Jakarta International Stadium, a factor of 24.9.

**Mikrotrans is the largest service.** In the ten months where every service type was published (October to December 2025 and February to August 2026), Mikrotrans holds 41.4 to 44.4 percent of all passengers, BRT holds 36.3 to 38.0 percent, and the remaining services (Angkutan Umum Integrasi, Transjabodetabek, Rusun and others) hold about a fifth. Mikrotrans also beats BRT in every one of the 20 months where both totals are known, starting in May 2024, the earliest Mikrotrans month obtained.

**The calendar rules the system.** BRT bottoms out in the Ramadan and Lebaran month in both full years (April 2024 at 82.7 percent of that year's average month, March 2025 at 86.2 percent) and peaks in October (115.5 and 114.3 percent). At daily level, holidays and weekends average 922,803 passengers against 1,400,953 on workdays, 34 percent lower. The quietest day in the daily data is Christmas Day 2025 with 780,826 passengers; the busiest full month is October 2025 with 40,360,840 passengers across all services, about 1.30 million per day.

**The pandemic hole was deep, and one month ran backwards.** Transjakarta's own press release puts the mid-2020 trough at 83,529 passengers per day across all services, down 91 percent. The published corridor daily averages for 2021 show BRT at 155,749 passengers per day in January 2021 (41 percent of the 2024 daily average), recovering to 199,978 by November 2021 (53 percent). In June 2021, during the Delta wave restrictions, the published weekend average exceeds the weekday average on all 13 corridors, the reverse of the normal pattern.

**The tail is long and flat.** Mikrotrans ran 94 routes in mid-2024 and 100 by August 2026; the full August 2026 files list 236 route rows across 10 service types. The top Mikrotrans route (JAK.29, Tanjung Priok to Sukapura) carried 325,755 passengers in July 2024, the median route carried 146,800, and the top 10 routes together hold only 19.0 percent. The busiest single station, Petukangan on Corridor 13, boarded 2,423,731 passengers in 2024, just 1.74 percent of BRT.

## Charts

![Monthly trend](charts/monthly_trend.png)

![Corridor share 2024](charts/corridor_share_2024.png)

![Passengers per km](charts/passengers_per_km.png)

![Service mix](charts/service_mix.png)

![Seasonality](charts/seasonality.png)

![Daily pattern](charts/daily_pattern.png)

![Pandemic snapshot](charts/pandemic_recovery.png)

![Route long tail](charts/route_longtail.png)

## Data sources

All passenger figures come from official PT Transportasi Jakarta documents published through its PPID public information channel, downloaded on 3 December 2026:

- PPID Transjakarta, Informasi Setiap Saat index: https://ppid.transjakarta.co.id/informasi/setiap-saat (91 documents used: monthly BRT and Mikrotrans tables, per-corridor and per-station recaps for 2024, per-route daily files, daily system totals, and the 2026 route-level spreadsheets)
- BPS, Statistik Transportasi DKI Jakarta 2023 (catalogue 8301007.31): 284.92 million passengers across all services in 2023, Corridor 1 share 6.76 percent. Used as an external check only.
- Corridor lengths: the route table of the TransJakarta article on Wikipedia, retrieved 3 December 2026.
- Context figures (first one-million-passenger day on 4 February 2020, 413 million passengers reported for 2025): Transjakarta coverage as summarised on Wikipedia; the 2025 figure is discussed in the audit below.

A note on the primary source named in the original plan: the monthly files on Jakarta Open Data (data.jakarta.go.id, published by Dishub DKI) could not be downloaded from the build environment at all (the server closed every connection), and the Kaggle mirror of the 2021 files needs Kaggle credentials that were not available. The PPID channel publishes the same underlying monthly series in richer form (daily and per-route breakdowns), so the project is built entirely on PPID documents and says so.

## Coverage, stated plainly

| Series | Coverage obtained |
| --- | --- |
| BRT monthly totals | Jan 2024 to Oct 2026, complete (Jan 2025 from the per-station daily file) |
| BRT by corridor | All of 2024 (corridor by month), Feb to Apr 2025 and Jan 2026 (corridor routes from daily files) |
| BRT by station | All of 2024 (243 station rows), Jan 2025 (253 station rows) |
| Mikrotrans monthly totals | May to Jul 2024, Jun 2025 to Oct 2026 |
| Mikrotrans by route | May to Jul 2024, Feb to Oct 2026 |
| All services by route | Feb to Aug 2026 complete; Sep and Oct 2026 BRT and Mikrotrans only |
| Daily totals | 21 service-months of daily tables (10 BRT, 8 Mikrotrans, 3 whole system), spanning Apr 2025 to Jan 2026 |
| Pandemic period | Corridor daily averages for Jan, Feb, Jun, Nov 2021 (published averages, not totals) |

Nothing before 2021 or for 2022 and 2023 could be obtained at route or monthly level; the 2023 BPS aggregate is the only anchor for those years.

## Method

1. `extract.py` holds the parsers. Source documents come in six shapes: daily tables (date, workday or holiday flag, passengers), daily tables split by route, route tables, corridor and station matrices, published daily averages, and the 2026 spreadsheets.
2. `build_data.py` builds `data_clean/` and validates as it goes. A table is accepted only when its rows reproduce the totals printed in the source document. All 14 station tables for 2024 reproduce their corridor totals exactly, passenger for passenger; the 253 station rows for January 2025 each sum exactly to their printed row total.
3. `analysis.py` computes every number quoted above and renders the charts from the cleaned CSVs only.
4. `notebook.ipynb` is the canonical walkthrough of the same analysis (its code cells were executed end to end against the cleaned data during the build).
5. `powerbi/` contains a Power BI Project (PBIP) with a TMDL semantic model over the cleaned CSVs and a four-page report definition. See `powerbi/README.md`; visual verification happens when the project is opened in Power BI Desktop.

## Data audit

- **Internal consistency is unusually strong.** The 2024 corridor recap sums exactly by row and by column to 139,018,391, and the 14 per-station files independently reproduce the same corridor totals. The recap's printed grand total of 139,047,173 adds a separate Mobile Apps row of 28,782, which is excluded from the corridor series here.
- **Two official series disagree slightly.** The monthly BRT chart PDFs for 2024 differ from the annual corridor recap: January 2024 Corridor 1 is 1,704,210 in the chart and 1,704,217 in the recap; Corridor 3 differs by 4,436 and Corridor 6 by 3,335. The recap is used throughout because it is the version that sums exactly.
- **One PPID file is mislabelled.** The document indexed as Mikrotrans daily passengers for March 2025 actually contains BRT Route 1 daily data, identical to the Route 1 section of the BRT per-route file for that month. It was excluded, and March 2025 Mikrotrans is treated as not published.
- **Corridor routes are not all of BRT.** The per-route daily files cover only the 14 corridor routes. In April 2025 they sum to 11,007,173 against a BRT daily-table total of 11,515,690, a gap of 508,517 (4.4 percent) from non-corridor BRT services. In January 2026 the same gap is only 574 passengers.
- **Names needed cleaning, numbers did not.** Mikrotrans route names wrap over two lines in the 2024 PDFs, so 9 route codes appeared with a full name in one month and a fragment in another; the canonical name per code is the longest variant. Corridor names follow the PPID recap labels (for example Corridor 2 is printed as Pulogadung 1 to Harmoni, although the corridor is often described today as Pulo Gadung to Monumen Nasional).
- **Some documents are images, not data.** The April 2024 Mikrotrans route file and the September and October 2021 average tables are image-only PDFs and could not be extracted; the 2018 and 2019 daily charts could not be assigned to dates reliably and are not used numerically.
- **External check against BPS and press figures.** BPS reports 284.92 million passengers for all services in 2023. For 2024, BRT is fully counted at 139.0 million and Mikrotrans annualises to about 163 million from its three published months; if the other services held their 2025-26 share of about 19 percent, the implied 2024 system total is roughly 375 to 390 million, a plausible growth path from the BPS base. The 413 million figure reported for full-year 2025 looks low against the PPID daily system tables (October to December 2025 alone average 38.5 million per month), so it appears to use a narrower counting basis. The difference is stated here, not resolved.

## Limitations

- Monthly system totals are complete only where the basis column in `monthly_system_totals.csv` says so; BRT-only and BRT plus Mikrotrans months are labelled as partial and are never mixed into the service mix chart.
- January 2025 BRT is a sum of station boardings from the per-station file, not a published BRT total; in 2024 the same construction reproduced corridor totals exactly, which is why it is accepted here.
- The 2021 figures are published daily averages for 13 corridors (Corridor 14 did not exist yet), not monthly totals; they are compared with the 2024 daily average, never added to monthly series.
- Corridor lengths come from Wikipedia's route table, not from a Transjakarta engineering document; passengers per km inherits any error in those lengths.
- Passenger counts are boardings as published by the operator. The documents do not distinguish paid entries from integrated or free transfers, and this analysis cannot either.

## How to run

```bash
# 1. Rebuild the cleaned data from the source documents in data_raw/
#    (requires Python 3 with pandas, and poppler's pdftotext on PATH)
python3 build_data.py

# 2. Recompute the findings and regenerate every chart
python3 analysis.py

# 3. Or open the notebook, which runs the same analysis end to end
jupyter notebook notebook.ipynb
```

## Project structure

```text
transjakarta-ridership-analysis/
  README.md                  this file
  notebook.ipynb             canonical analysis notebook
  extract.py                 parsers for the PPID source documents
  build_data.py              builds and validates data_clean/
  analysis.py                findings and charts
  make_notebook.py           regenerates notebook.ipynb
  build_powerbi.py           regenerates the PBIP project
  data_raw/ppid/             the 91 source documents as downloaded
  data_clean/                fact_passengers.csv, monthly_system_totals.csv,
                             dim_corridor.csv, daily_totals.csv,
                             fact_station_2024.csv, fact_station_2025_01.csv,
                             corridor_daily_average_2021.csv
  charts/                    the eight charts used above
  powerbi/                   Power BI Project (PBIP), see powerbi/README.md
```

## Author

Andika Pratama Zaid. Data: PT Transportasi Jakarta (PPID), BPS, and Wikipedia contributors for corridor lengths. No AI-generated images are used anywhere in this project; every chart is rendered from the cleaned data.
