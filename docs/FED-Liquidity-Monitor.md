# FED Liquidity Monitor

## Purpose
A macro dashboard section for the JC Trading Terminal that tracks US dollar liquidity conditions and makes the Federal Reserve balance-sheet regime explicit. This is an analytics specification, not an automatic trading signal.

## Dashboard layout

### 1. Federal Reserve balance sheet
- Total assets (FRED series: WALCL), in USD billions.
- Weekly change and 4-week change, both absolute and percentage.
- Chart with weekly history and an optional 52-week comparison.
- Display the observation date and data publication date separately.

### 2. Treasury and mortgage-backed securities
- Treasury securities held outright.
- Mortgage-backed securities held outright.
- Show weekly changes and distinguish maturities/runoff from outright sales where source data permits.

### 3. Bank reserves and liquidity facilities
- Reserve balances with Federal Reserve Banks (WRESBAL).
- Treasury General Account (WTREGEN).
- Overnight Reverse Repurchase Agreements (RRPONTSYD).
- Show each series separately; do not label their sum as a definitive measure of market liquidity.

### 4. Regime classification
Use transparent, rule-based labels:
- **QT / balance-sheet runoff:** total assets trend lower over a sustained period.
- **Technical reserve-management purchases:** purchases intended to maintain ample reserves; do not automatically classify as QE.
- **QE:** only label when the Fed explicitly announces a large-scale asset-purchase programme intended to ease financial conditions.
- **Mixed / unclear:** use when the data do not support a confident classification.

Never infer QE from one weekly increase in total assets.

## Visual design
- Top KPI cards: Total assets, weekly change, 4-week change, reserve balances.
- Main chart: total assets with selectable 1Y, 3Y and 5Y ranges.
- Secondary chart: Treasury holdings and MBS.
- Liquidity panel: reserves, TGA and ON RRP as separate time series.
- Regime badge with a short explanation and links to source data.
- Add BTC, ETH and SOL comparison overlays only as optional context; clearly state that correlation does not establish causation.

## Data sources
- Federal Reserve H.4.1 release: https://www.federalreserve.gov/releases/h41/
- FRED WALCL: https://fred.stlouisfed.org/series/WALCL
- FRED WRESBAL: https://fred.stlouisfed.org/series/WRESBAL
- FRED WTREGEN: https://fred.stlouisfed.org/series/WTREGEN
- FRED RRPONTSYD: https://fred.stlouisfed.org/series/RRPONTSYD

## Data and interpretation safeguards
- Preserve source units and frequency; identify weekly series and release dates.
- Show missing/stale data rather than silently carrying values forward.
- Do not treat balance-sheet size alone as a complete measure of global liquidity.
- Do not describe reserve-management purchases as QE unless the Fed's stated purpose and programme support that label.
- Include a source link and last-updated timestamp for every series.
