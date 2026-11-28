# Power BI delivery guide (P1-T7)

Power BI only **presents** data: every number comes from the dbt GOLD layer, already tested.
Connection is read-only (`PBI_USER` → role `REPORTER` → `SELECT` on `FX.GOLD` only), in **Import** mode.

## 0. Prerequisites
- Power BI Desktop (Microsoft Store, free), a recent build: the Snowflake connector's **Key Pair** option needs it.
- The private key created in P1-T3: `.secrets\pbi_user_rsa_key.p8` (never commit it).

## 1. Connect (Get Data → Snowflake)
| Field | Value |
|---|---|
| Server | `abifazl-ey77394.snowflakecomputing.com` |
| Warehouse | `WH_XS` |
| Advanced → Role | `REPORTER` |
| Data connectivity mode | **Import** |
| Authentication | **Key Pair** (left menu) |
| Username | `PBI_USER` |
| Private key | open `.secrets\pbi_user_rsa_key.p8` in Notepad, copy **everything** including the `-----BEGIN PRIVATE KEY-----` / `-----END PRIVATE KEY-----` lines, paste it |
| Passphrase | leave empty (the key is not encrypted) |

In the Navigator, expand `FX → GOLD` and tick **DIM_INDICATOR**, **FCT_INDICATOR_DAILY**, **MART_FX_MONTHLY** → **Load**.

## 2. Model
### 2a. Date table
Modeling → **New table**:
```DAX
Date =
VAR _min = MIN ( FCT_INDICATOR_DAILY[OBS_DATE] )
VAR _max = MAX ( FCT_INDICATOR_DAILY[OBS_DATE] )
RETURN
    ADDCOLUMNS (
        CALENDAR ( DATE ( YEAR ( _min ), 1, 1 ), DATE ( YEAR ( _max ), 12, 31 ) ),
        "Year", YEAR ( [Date] ),
        "Month", FORMAT ( [Date], "yyyy-mm" ),
        "Month Start", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 )
    )
```
Table tools → **Mark as date table** → column `Date`.

### 2b. Relationships (Model view, all single-direction, many-to-one)
| From (many) | To (one) |
|---|---|
| `FCT_INDICATOR_DAILY[INDICATOR_CODE]` | `DIM_INDICATOR[INDICATOR_CODE]` |
| `MART_FX_MONTHLY[INDICATOR_CODE]` | `DIM_INDICATOR[INDICATOR_CODE]` |
| `FCT_INDICATOR_DAILY[OBS_DATE]` | `Date[Date]` |
| `MART_FX_MONTHLY[MONTH]` | `Date[Date]` |

### 2c. Measures (Home → New measure, put them in `FCT_INDICATOR_DAILY`)
```DAX
Avg Value = AVERAGE ( FCT_INDICATOR_DAILY[VALUE] )
```
```DAX
Avg Value PM = CALCULATE ( [Avg Value], DATEADD ( 'Date'[Date], -1, MONTH ) )
```
```DAX
MoM % = DIVIDE ( [Avg Value] - [Avg Value PM], [Avg Value PM] )
```
```DAX
30D Avg =
VAR _end = MAX ( 'Date'[Date] )
RETURN
    CALCULATE ( [Avg Value], DATESINPERIOD ( 'Date'[Date], _end, -30, DAY ) )
```
```DAX
30D Volatility =
VAR _end = MAX ( 'Date'[Date] )
RETURN
    CALCULATE (
        STDEV.S ( FCT_INDICATOR_DAILY[VALUE] ),
        DATESINPERIOD ( 'Date'[Date], _end, -30, DAY )
    )
```
```DAX
Band Upper = [30D Avg] + [30D Volatility]
```
```DAX
Band Lower = [30D Avg] - [30D Volatility]
```
```DAX
Latest Value = LASTNONBLANKVALUE ( 'Date'[Date], SUM ( FCT_INDICATOR_DAILY[VALUE] ) )
```
Format: `MoM %` as Percentage (2 decimals); the value measures as Decimal (2 decimals).

## 3. Report: one page, 4 visuals
Page title: **Chilean indicators — UF, USD/CLP, EUR/CLP**.

1. **UF (line chart)** — X: `Date[Date]`, Y: `Avg Value`. Filter on this visual: `DIM_INDICATOR[INDICATOR_CODE]` = `uf`.
2. **USD/CLP with 30-day volatility band (line chart)** — X: `Date[Date]`, Y: `Avg Value`, `Band Upper`, `Band Lower`. Filter: `INDICATOR_CODE` = `dolar`. Format the two band lines thin and dashed, same light colour.
3. **MoM % (clustered column chart)** — X: `MART_FX_MONTHLY[MONTH]` (turn off the date hierarchy), Y: Average of `MART_FX_MONTHLY[MOM_PCT]`, Legend: `DIM_INDICATOR[INDICATOR_NAME]`. Filter: `INDICATOR_CODE` in `uf`, `dolar`, `euro`.
4. **KPI cards** — three **Card** visuals with `Latest Value`, each filtered to `uf`, `dolar`, `euro` (title them "UF", "USD/CLP", "EUR/CLP").

Optional slicer: `Date[Month]`.

### Axis rule (applies to every chart here)
- **Every value axis includes zero.** Never truncate an axis to make movement look bigger.
- If a zero-based chart shows nothing useful (e.g. UF or USD/CLP **levels**: daily moves are under 1–2% of the value, so the line is flat), **change the chart or the metric, not the axis**: plot % change since Jan 1, daily % change, or MoM % instead.
- That is why the page shows *Cumulative % YTD* and *Daily % Change* lines (both naturally centred on 0) instead of raw levels; the levels appear only as KPI cards.

**Extra measures used by the two line charts** (in `FCT_INDICATOR_DAILY`, format Percentage):
```DAX
Cumulative % YTD =
VAR _y = MAX ( 'Date'[Year] )
VAR _firstDate = CALCULATE ( MIN ( FCT_INDICATOR_DAILY[OBS_DATE] ), REMOVEFILTERS ( 'Date' ), 'Date'[Year] = _y )
VAR _base = CALCULATE ( [Avg Value], REMOVEFILTERS ( 'Date' ), 'Date'[Date] = _firstDate )
RETURN IF ( NOT ISBLANK ( [Avg Value] ), DIVIDE ( [Avg Value], _base ) - 1 )
```
```DAX
Daily % Change = AVERAGE ( FCT_INDICATOR_DAILY[PCT_CHANGE] )
```
```DAX
30D Return Volatility =
VAR _end = MAX ( 'Date'[Date] )
RETURN CALCULATE ( STDEV.S ( FCT_INDICATOR_DAILY[PCT_CHANGE] ), DATESINPERIOD ( 'Date'[Date], _end, -30, DAY ) )
```
```DAX
Return Band Upper = [30D Return Volatility]
```
```DAX
Return Band Lower = - [30D Return Volatility]
```
Visual 1 becomes **Cumulative % change since Jan 1** (X `Date[Date]`, Y `Cumulative % YTD`, Legend `INDICATOR_NAME`, filter uf/dolar/euro).
Visual 2 becomes **USD/CLP daily % change with 30-day ±1σ band** (Y `Daily % Change`, `Return Band Upper`, `Return Band Lower`, filter dolar).

### Month axis rule
All three charts share **the same categorical X axis: `Date[Month Label]`** ("ene 2026"…"dic 2026", sorted by `Month Start`, *Show items with no data* on), so every chart shows every month in the same position. A continuous daily date axis lets Power BI choose its own tick spacing (every 2 months, starting at different months per chart), so the line charts work at monthly grain:
```DAX
Cumulative % Month End =
VAR _y = MAX ( 'Date'[Year] )
VAR _firstDate = CALCULATE ( MIN ( FCT_INDICATOR_DAILY[OBS_DATE] ), REMOVEFILTERS ( 'Date' ), 'Date'[Year] = _y )
VAR _base = CALCULATE ( [Avg Value], REMOVEFILTERS ( 'Date' ), 'Date'[Date] = _firstDate )
VAR _last = LASTNONBLANKVALUE ( 'Date'[Date], [Avg Value] )
RETURN IF ( NOT ISBLANK ( _last ), DIVIDE ( _last, _base ) - 1 )
```
```DAX
Daily Move Std Dev = STDEV.S ( FCT_INDICATOR_DAILY[PCT_CHANGE] )
Daily Move Upper = [Daily % Change] + [Daily Move Std Dev]
Daily Move Lower = [Daily % Change] - [Daily Move Std Dev]
```

## 4. Save and export
1. **File → Save as → Power BI project (.pbip)** → save as `delivery\chile-fx.pbip`.
   (If `.pbip` isn't offered: File → Options → Preview features → enable *Power BI Project (.pbip) save option*, restart.)
   The project folder's own `.gitignore` keeps `cache.abf` (the imported data) and `localSettings.json` out of git; no credentials are stored in the project.
2. Screenshot the page (Win+Shift+S) and save it as **`delivery\dashboard.png`**. Optional: one close-up of the USD band as `delivery\usd_band.png`.
3. Tell Claude "**pbi done**" — the commit script checks the files exist and that no key material is inside `delivery\`.

## Refresh
Import mode: **Home → Refresh** after the 22:00 DAG run. `WH_XS` resumes for the query and auto-suspends after 60 s.
