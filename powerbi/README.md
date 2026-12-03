# Power BI dashboard: TransJakartaRidership (PBIP)

This folder contains a Power BI Project (PBIP) version of the analysis: a TMDL semantic model over the cleaned CSVs in `../data_clean/` and a report definition with four pages.

## What is inside

- `TransJakartaRidership.pbip`: the project file to open.
- `TransJakartaRidership.SemanticModel/`: the model in TMDL format.
  - Tables: `fact_passengers` (monthly passengers by service type and route), `dim_date` (monthly calendar, generated in Power Query), `dim_route` (distinct routes from the fact table), `dim_corridor` (the 14 BRT corridors with route length in km).
  - Relationships: fact to dim_date on month start, fact to dim_route on a service and route key, fact to dim_corridor on the corridor number (BRT corridor rows only, other services keep a blank corridor).
  - Measures: Total Passengers, Corridor Share %, YoY Growth %, Monthly Average Passengers, Passengers per Km.
- `TransJakartaRidership.Report/`: the report in PBIR format with four pages.
  - **Overview**: total and monthly average cards, YoY card, monthly trend by service type, totals by service type, year and service slicers.
  - **Corridors**: passengers by corridor, passengers per route km by corridor, corridor share card and slicer.
  - **Service Mix**: monthly totals stacked by service type, share donut, service summary table.
  - **Seasonality and Routes**: month-of-year lines per year, passengers by route, service and year slicers.

## How to open and refresh

1. Install Power BI Desktop (any build from mid 2024 or later opens PBIP projects).
2. Before opening, set the data folder path. The model reads the CSVs through a text parameter called `DataPath`, defined in `TransJakartaRidership.SemanticModel/definition/model.tmdl`. Edit the placeholder value in that file to the absolute path of this project's `data_clean` folder on your machine, for example `C:\\Users\\you\\transjakarta-ridership-analysis\\data_clean` (keep the double backslashes in the TMDL file). You can also change it later inside Power BI Desktop under Transform data, Manage parameters.
3. Open `TransJakartaRidership.pbip` and press Refresh. All four tables load from the CSVs; no other data source is used.
4. To update the dashboard with newer data, rebuild the CSVs first (`python3 build_data.py` in the project root, which re-reads the PPID source documents in `data_raw/`) and refresh again.

## Honest status note

The model and report definitions in this folder were authored as text (TMDL and PBIR) and checked for structural and JSON validity, but they have not been rendered in Power BI Desktop in the build environment, which has no Power BI installation. Visual verification, including layout, number formats, and the first refresh against the CSVs, happens when you open the project in Power BI Desktop. If Desktop offers to upgrade the report definition version on first save, accepting is expected and harmless.
