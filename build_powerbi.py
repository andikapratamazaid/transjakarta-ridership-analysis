"""Generate the Power BI Project (PBIP) in powerbi/.

Layout produced:
  powerbi/TransJakartaRidership.pbip
  powerbi/TransJakartaRidership.SemanticModel/definition.pbism + definition/*.tmdl
  powerbi/TransJakartaRidership.Report/definition.pbir + definition/...

The semantic model loads the cleaned CSVs from data_clean/ through a text
parameter expression (DataPath) defined in model.tmdl. The report definition
uses the PBIR format with 4 pages. Visual layout is verified when the project
is opened in Power BI Desktop (see powerbi/README.md).
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
PB = os.path.join(BASE, "powerbi")
SM = os.path.join(PB, "TransJakartaRidership.SemanticModel")
RP = os.path.join(PB, "TransJakartaRidership.Report")
os.makedirs(os.path.join(SM, "definition", "tables"), exist_ok=True)
os.makedirs(os.path.join(RP, "definition", "pages"), exist_ok=True)

def write(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def write_json(path, obj):
    write(path, json.dumps(obj, indent=2))

# ------------------------------------------------------------------ .pbip
write_json(os.path.join(PB, "TransJakartaRidership.pbip"), {
    "version": "1.0",
    "artifacts": [
        {"report": {"path": "TransJakartaRidership.Report"}},
        {"dataset": {"path": "TransJakartaRidership.SemanticModel"}},
    ],
    "settings": {"enableAutoRecovery": True},
})

# --------------------------------------------------------- semantic model
write_json(os.path.join(SM, "definition.pbism"), {"version": "4.0", "settings": {}})
write(os.path.join(SM, "definition", "database.tmdl"),
      "database\n\tcompatibilityLevel: 1600\n")

write(os.path.join(SM, "definition", "model.tmdl"), """model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-US

ref table fact_passengers
ref table dim_date
ref table dim_route
ref table dim_corridor

ref relationship rel_fact_date
ref relationship rel_fact_route
ref relationship rel_fact_corridor

expression DataPath = "C:\\\\REPLACE_ME\\\\transjakarta-ridership-analysis\\\\data_clean" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]

annotation PBI_QueryOrder = ["DataPath","fact_passengers","dim_date","dim_route","dim_corridor"]
""")

write(os.path.join(SM, "definition", "relationships.tmdl"), """relationship rel_fact_date
\tfromColumn: fact_passengers.month_start
\ttoColumn: dim_date.date

relationship rel_fact_route
\tfromColumn: fact_passengers.route_key
\ttoColumn: dim_route.route_key

relationship rel_fact_corridor
\tfromColumn: fact_passengers.corridor_key
\ttoColumn: dim_corridor.corridor
""")

write(os.path.join(SM, "definition", "tables", "fact_passengers.tmdl"), """table fact_passengers

\tcolumn year
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn month
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: month

\tcolumn service_type
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: service_type

\tcolumn route_code
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_code

\tcolumn route_name
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_name

\tcolumn passengers
\t\tdataType: int64
\t\tformatString: #,0
\t\tsummarizeBy: sum
\t\tsourceColumn: passengers

\tcolumn month_start
\t\tdataType: dateTime
\t\tsummarizeBy: none
\t\tsourceColumn: month_start

\tcolumn route_key
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_key

\tcolumn corridor_key
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: corridor_key

\tmeasure 'Total Passengers' = SUM(fact_passengers[passengers])
\t\tformatString: #,0

\tmeasure 'Corridor Share %' =
\t\t\tVAR CorridorTotal = [Total Passengers]
\t\t\tVAR AllCorridors = CALCULATE([Total Passengers], ALL(dim_corridor))
\t\t\tRETURN
\t\t\t\tDIVIDE(CorridorTotal, AllCorridors)
\t\tformatString: 0.0%

\tmeasure 'YoY Growth %' =
\t\t\tVAR PrevYear = CALCULATE([Total Passengers], SAMEPERIODLASTYEAR(dim_date[date]))
\t\t\tRETURN
\t\t\t\tDIVIDE([Total Passengers] - PrevYear, PrevYear)
\t\tformatString: 0.0%

\tmeasure 'Monthly Average Passengers' = DIVIDE([Total Passengers], DISTINCTCOUNT(dim_date[year_month]))
\t\tformatString: #,0

\tmeasure 'Passengers per Km' = DIVIDE([Total Passengers], SUM(dim_corridor[length_km]))
\t\tformatString: #,0

\tpartition fact_passengers = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t\tSource = Csv.Document(File.Contents(DataPath & "\\\\fact_passengers.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]),
\t\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
\t\t\t\t\tTyped = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}, {"month", Int64.Type}, {"passengers", Int64.Type}}),
\t\t\t\t\tAddMonthStart = Table.AddColumn(Typed, "month_start", each #date([year], [month], 1), type date),
\t\t\t\t\tAddRouteKey = Table.AddColumn(AddMonthStart, "route_key", each [service_type] & "|" & [route_code], type text),
\t\t\t\t\tAddCorridorKey = Table.AddColumn(AddRouteKey, "corridor_key", each if [service_type] = "BRT" then (try Number.FromText([route_code]) otherwise null) else null, type nullable number)
\t\t\t\tin
\t\t\t\t\tAddCorridorKey
""")

write(os.path.join(SM, "definition", "tables", "dim_date.tmdl"), """table dim_date

\tcolumn date
\t\tdataType: dateTime
\t\tsummarizeBy: none
\t\tsourceColumn: date

\tcolumn year
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: year

\tcolumn month
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: month

\tcolumn month_name
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: month_name

\tcolumn year_month
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: year_month
\t\tsortByColumn: date

\tpartition dim_date = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t\tDates = List.Generate(() => #date(2024, 1, 1), each _ <= #date(2026, 10, 1), each Date.AddMonths(_, 1)),
\t\t\t\t\tToTable = Table.FromList(Dates, Splitter.SplitByNothing(), {"date"}),
\t\t\t\t\tAddYear = Table.AddColumn(ToTable, "year", each Date.Year([date]), Int64.Type),
\t\t\t\t\tAddMonth = Table.AddColumn(AddYear, "month", each Date.Month([date]), Int64.Type),
\t\t\t\t\tAddName = Table.AddColumn(AddMonth, "month_name", each Date.MonthName([date], "en-US"), type text),
\t\t\t\t\tAddYM = Table.AddColumn(AddName, "year_month", each Text.From([year]) & "-" & Text.PadStart(Text.From([month]), 2, "0"), type text)
\t\t\t\tin
\t\t\t\t\tAddYM
""")

write(os.path.join(SM, "definition", "tables", "dim_route.tmdl"), """table dim_route

\tcolumn route_key
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_key

\tcolumn service_type
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: service_type

\tcolumn route_code
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_code

\tcolumn route_name
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: route_name

\tpartition dim_route = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t\tSource = Csv.Document(File.Contents(DataPath & "\\\\fact_passengers.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]),
\t\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
\t\t\t\t\tCols = Table.SelectColumns(Promoted, {"service_type", "route_code", "route_name"}),
\t\t\t\t\tAddKey = Table.AddColumn(Cols, "route_key", each [service_type] & "|" & [route_code], type text),
\t\t\t\t\tDistinct = Table.Distinct(AddKey, {"route_key"})
\t\t\t\tin
\t\t\t\t\tDistinct
""")

write(os.path.join(SM, "definition", "tables", "dim_corridor.tmdl"), """table dim_corridor

\tcolumn corridor
\t\tdataType: int64
\t\tsummarizeBy: none
\t\tsourceColumn: corridor

\tcolumn name
\t\tdataType: string
\t\tsummarizeBy: none
\t\tsourceColumn: name

\tcolumn length_km
\t\tdataType: double
\t\tformatString: 0.00
\t\tsummarizeBy: sum
\t\tsourceColumn: length_km

\tcolumn passengers_2024
\t\tdataType: int64
\t\tformatString: #,0
\t\tsummarizeBy: sum
\t\tsourceColumn: passengers_2024

\tpartition dim_corridor = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t\tSource = Csv.Document(File.Contents(DataPath & "\\\\dim_corridor.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]),
\t\t\t\t\tPromoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
\t\t\t\t\tTyped = Table.TransformColumnTypes(Promoted, {{"corridor", Int64.Type}, {"length_km", type number}, {"passengers_2024", Int64.Type}})
\t\t\t\tin
\t\t\t\t\tTyped
""")

# ---------------------------------------------------------------- report
write_json(os.path.join(RP, "definition.pbir"), {
    "version": "4.0",
    "datasetReference": {"byPath": {"path": "../TransJakartaRidership.SemanticModel"}},
})
write_json(os.path.join(RP, "definition", "report.json"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json",
    "name": "TransJakartaRidership",
    "themeCollection": {"baseTheme": {"name": "CY24SU10", "type": "SharedResources"}},
    "settings": {
        "useStylableVisualContainerHeader": True,
        "defaultVisualContainerHeight": 200,
        "defaultVisualContainerWidth": 320,
    },
    "layoutOptimization": 0,
})

def col(table, prop):
    return {"Column": {"Expression": {"SourceRef": {"Source": table}}, "Property": prop}}

def meas(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Source": "fact_passengers"}}, "Property": prop}}

def proj(field, qref, nref, active=True):
    return {"field": field, "queryRef": qref, "nativeQueryRef": nref, "active": active}

def visual(name, vtype, x, y, w, h, query_state, sort=None, title=None, z=0):
    v = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": query_state},
            "drillFilterOtherVisuals": True,
            "hasDefaultSort": bool(sort),
        },
    }
    if sort:
        v["visual"]["query"]["sortDefinition"] = {"sort": sort, "isDefaultSort": True}
    if title:
        v["visual"]["visualContainerObjects"] = {
            "title": [{"properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
            }}]
        }
    return v

def sort_by(field, qref, direction="Ascending"):
    return {"field": field, "direction": direction}

TOTAL = meas("Total Passengers")
YM = col("dim_date", "year_month")
MO = col("dim_date", "month_name")
MON = col("dim_date", "month")
YR = col("dim_date", "year")
SVC = col("fact_passengers", "service_type")
CNAME = col("dim_corridor", "name")
RCODE = col("dim_route", "route_code")

pages = {}

# Page 1: Overview
pages["overviewPage000001"] = ("Overview", [
    visual("ovCardTotal00001", "card", 20, 20, 300, 120,
           {"Values": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           title="Total passengers (selected period)"),
    visual("ovCardAvg0000001", "card", 340, 20, 300, 120,
           {"Values": {"projections": [proj(meas("Monthly Average Passengers"), "fact_passengers.Monthly Average Passengers", "Monthly Average Passengers")]}},
           title="Monthly average passengers"),
    visual("ovCardYoY0000001", "card", 660, 20, 300, 120,
           {"Values": {"projections": [proj(meas("YoY Growth %"), "fact_passengers.YoY Growth %", "YoY Growth %")]}},
           title="Year on year growth"),
    visual("ovTrend00000001", "lineChart", 20, 160, 760, 340,
           {"Category": {"projections": [proj(YM, "dim_date.year_month", "Year Month")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]},
            "Series": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]}},
           sort=[sort_by(YM, "dim_date.year_month")],
           title="Passengers per month by service type"),
    visual("ovSvcBar0000001", "clusteredBarChart", 800, 160, 460, 340,
           {"Category": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           sort=[sort_by(TOTAL, "fact_passengers.Total Passengers", "Descending")],
           title="Total passengers by service type"),
    visual("ovSlicerYear001", "slicer", 20, 520, 300, 160,
           {"Values": {"projections": [proj(YR, "dim_date.year", "Year")]}},
           title="Year"),
    visual("ovSlicerSvc0001", "slicer", 340, 520, 440, 160,
           {"Values": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]}},
           title="Service type"),
])

# Page 2: Corridors
pages["corridorPage00001"] = ("Corridors", [
    visual("coBarTotal00001", "clusteredBarChart", 20, 20, 620, 480,
           {"Category": {"projections": [proj(CNAME, "dim_corridor.name", "Corridor")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           sort=[sort_by(TOTAL, "fact_passengers.Total Passengers", "Descending")],
           title="Passengers by BRT corridor"),
    visual("coBarPerKm00001", "clusteredBarChart", 660, 20, 600, 480,
           {"Category": {"projections": [proj(CNAME, "dim_corridor.name", "Corridor")]},
            "Y": {"projections": [proj(meas("Passengers per Km"), "fact_passengers.Passengers per Km", "Passengers per Km")]}},
           sort=[sort_by(meas("Passengers per Km"), "fact_passengers.Passengers per Km", "Descending")],
           title="Passengers per route km by corridor"),
    visual("coCardShare0001", "card", 20, 520, 300, 120,
           {"Values": {"projections": [proj(meas("Corridor Share %"), "fact_passengers.Corridor Share %", "Corridor Share %")]}},
           title="Share of BRT (selected corridor)"),
    visual("coSlicer0000001", "slicer", 340, 520, 600, 160,
           {"Values": {"projections": [proj(CNAME, "dim_corridor.name", "Corridor")]}},
           title="Corridor"),
])

# Page 3: Service Mix
pages["svcMixPage0000001"] = ("Service Mix", [
    visual("smStacked000001", "barChart", 20, 20, 820, 420,
           {"Category": {"projections": [proj(YM, "dim_date.year_month", "Year Month")]},
            "Series": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           sort=[sort_by(YM, "dim_date.year_month")],
           title="Monthly passengers stacked by service type"),
    visual("smDonut00000001", "donutChart", 860, 20, 400, 420,
           {"Category": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           title="Share by service type"),
    visual("smTable00000001", "table", 20, 460, 1240, 220,
           {"Values": {"projections": [
               proj(SVC, "fact_passengers.service_type", "Service Type"),
               proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers"),
               proj(meas("Monthly Average Passengers"), "fact_passengers.Monthly Average Passengers", "Monthly Average Passengers"),
           ]}},
           title="Service type summary"),
])

# Page 4: Seasonality and Routes
pages["seasonPage000001"] = ("Seasonality and Routes", [
    visual("seLine000000001", "lineChart", 20, 20, 760, 340,
           {"Category": {"projections": [proj(MON, "dim_date.month", "Month")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]},
            "Series": {"projections": [proj(YR, "dim_date.year", "Year")]}},
           sort=[sort_by(MON, "dim_date.month")],
           title="Passengers by month of year, one line per year"),
    visual("seRouteBar00001", "clusteredBarChart", 800, 20, 460, 560,
           {"Category": {"projections": [proj(RCODE, "dim_route.route_code", "Route")]},
            "Y": {"projections": [proj(TOTAL, "fact_passengers.Total Passengers", "Total Passengers")]}},
           sort=[sort_by(TOTAL, "fact_passengers.Total Passengers", "Descending")],
           title="Passengers by route (all routes, sorted)"),
    visual("seSlicerSvc001", "slicer", 20, 380, 360, 200,
           {"Values": {"projections": [proj(SVC, "fact_passengers.service_type", "Service Type")]}},
           title="Service type"),
    visual("seSlicerYear01", "slicer", 400, 380, 360, 200,
           {"Values": {"projections": [proj(YR, "dim_date.year", "Year")]}},
           title="Year"),
])

write_json(os.path.join(RP, "definition", "pages", "pages.json"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    "pageOrder": list(pages.keys()),
    "activePageName": "overviewPage000001",
})
for pid, (display, visuals) in pages.items():
    pdir = os.path.join(RP, "definition", "pages", pid)
    os.makedirs(os.path.join(pdir, "visuals"), exist_ok=True)
    write_json(os.path.join(pdir, "page.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
        "name": pid,
        "displayName": display,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
        "visualInteractions": [],
    })
    for v in visuals:
        vdir = os.path.join(pdir, "visuals", v["name"])
        os.makedirs(vdir, exist_ok=True)
        write_json(os.path.join(vdir, "visual.json"), v)

print("PBIP generated:", sum(len(v) for _, v in pages.values()), "visuals on", len(pages), "pages")
