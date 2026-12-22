import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Upstox Gap Screener", layout="wide")

st.title("Upstox Gap Up / Gap Down Screener")
st.write(
    "Screens stocks with >=1% gap where the 1st candle matches the gap direction "
    "and the 2nd candle does not breach its High (Gap Up) or Low (Gap Down). "
    "Also shows **Current Price vs VWAP** and **Current ATR (14)**."
)

# Stock Universes (NSE sheets + All F&O)
UNIVERSES = {
    "Nifty 50": [
        "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
        "BAJAJ-AUTO", "BAJAJFINSV", "BAJFINANCE", "BEL", "BHARTIARTL",
        "CIPLA", "COALINDIA", "DRREDDY", "EICHERMOT", "ETERNAL",
        "GRASIM", "HCLTECH", "HDFCBANK", "HDFCLIFE", "HEROMOTOCO",
        "HINDALCO", "HINDUNILVR", "ICICIBANK", "INDUSINDBK", "INFY",
        "ITC", "JIOFIN", "JSWSTEEL", "KOTAKBANK", "LT",
        "M&M", "MARUTI", "NESTLEIND", "NTPC", "ONGC",
        "POWERGRID", "RELIANCE", "SBILIFE", "SBIN", "SHRIRAMFIN",
        "SUNPHARMA", "TATACONSUM", "TATASTEEL", "TCS", "TECHM",
        "TITAN", "TMPV", "TRENT", "ULTRACEMCO", "WIPRO",
    ],
    "Nifty Next 50": [
        "ABB", "ADANIENSOL", "ADANIGREEN", "ADANIPOWER", "AMBUJACEM",
        "BAJAJHFL", "BAJAJHLDNG", "BANKBARODA", "BOSCHLTD", "BPCL",
        "BRITANNIA", "CANBK", "CGPOWER", "CHOLAFIN", "DABUR",
        "DIVISLAB", "DMART", "GAIL", "GODREJCP", "HAL",
        "HAVELLS", "HYUNDAI", "ICICIGI", "ICICIPRULI", "INDHOTEL",
        "INDIGO", "IOC", "IRFC", "JSWENERGY", "LICI",
        "LODHA", "LTIM", "MOTHERSON", "NAUKRI", "PFC",
        "PIDILITIND", "PNB", "RECLTD", "SHREECEM", "SIEMENS",
        "SWIGGY", "TATAPOWER", "TORNTPHARM", "TVSMOTOR", "UNITDSPR",
        "VBL", "VEDL", "ZYDUSLIFE",
    ],
    "Nifty 100 (50 + Next 50)": [
        "ABB", "ADANIENSOL", "ADANIENT", "ADANIGREEN", "ADANIPORTS",
        "ADANIPOWER", "AMBUJACEM", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
        "BAJAJ-AUTO", "BAJAJFINSV", "BAJAJHFL", "BAJAJHLDNG", "BAJFINANCE",
        "BANKBARODA", "BEL", "BHARTIARTL", "BOSCHLTD", "BPCL",
        "BRITANNIA", "CANBK", "CGPOWER", "CHOLAFIN", "CIPLA",
        "COALINDIA", "DABUR", "DIVISLAB", "DMART", "DRREDDY",
        "EICHERMOT", "ETERNAL", "GAIL", "GODREJCP", "GRASIM",
        "HAL", "HAVELLS", "HCLTECH", "HDFCBANK", "HDFCLIFE",
        "HEROMOTOCO", "HINDALCO", "HINDUNILVR", "HYUNDAI", "ICICIBANK",
        "ICICIGI", "ICICIPRULI", "INDHOTEL", "INDIGO", "INDUSINDBK",
        "INFY", "IOC", "IRFC", "ITC", "JIOFIN",
        "JSWENERGY", "JSWSTEEL", "KOTAKBANK", "LICI", "LODHA",
        "LT", "LTIM", "M&M", "MARUTI", "MOTHERSON",
        "NAUKRI", "NESTLEIND", "NTPC", "ONGC", "PFC",
        "PIDILITIND", "PNB", "POWERGRID", "RECLTD", "RELIANCE",
        "SBILIFE", "SBIN", "SHREECEM", "SHRIRAMFIN", "SIEMENS",
        "SUNPHARMA", "SWIGGY", "TATACONSUM", "TATAPOWER", "TATASTEEL",
        "TCS", "TECHM", "TITAN", "TMPV", "TORNTPHARM",
        "TRENT", "TVSMOTOR", "ULTRACEMCO", "UNITDSPR", "VBL",
        "VEDL", "WIPRO", "ZYDUSLIFE",
    ],
    "Nifty bank": [
        "AUBANK", "AXISBANK", "BANKBARODA", "CANBK", "FEDERALBNK",
        "HDFCBANK", "ICICIBANK", "IDFCFIRSTB", "INDUSINDBK", "KOTAKBANK",
        "PNB", "SBIN",
    ],
    "Nifty Fin serve": [
        "AXISBANK", "BAJAJFINSV", "BAJFINANCE", "CHOLAFIN", "HDFCAMC",
        "HDFCBANK", "HDFCLIFE", "ICICIBANK", "ICICIGI", "ICICIPRULI",
        "JIOFIN", "KOTAKBANK", "LICHSGFIN", "MUTHOOTFIN", "PFC",
        "RECLTD", "SBICARD", "SBILIFE", "SBIN", "SHRIRAMFIN",
    ],
    "Nifty IT": [
        "COFORGE", "HCLTECH", "INFY", "LTIM", "MPHASIS",
        "OFSS", "PERSISTENT", "TCS", "TECHM", "WIPRO",
    ],
    "Nifty Auto": [
        "ASHOKLEY", "BAJAJ-AUTO", "BALKRISIND", "BHARATFORG", "BOSCHLTD",
        "EICHERMOT", "EXIDEIND", "HEROMOTOCO", "M&M", "MARUTI",
        "MOTHERSON", "MRF", "TIINDIA", "TMPV", "TVSMOTOR",
    ],
    "Nifty FMCG": [
        "BRITANNIA", "COLPAL", "DABUR", "EMAMILTD", "GODREJCP",
        "HINDUNILVR", "ITC", "MARICO", "NESTLEIND", "PATANJALI",
        "RADICO", "TATACONSUM", "UBL", "UNITDSPR", "VBL",
    ],
    "NIFTY Metal": [
        "ADANIENT", "APLAPOLLO", "HINDALCO", "HINDCOPPER", "HINDZINC",
        "JINDALSTEL", "JSL", "JSWSTEEL", "LLOYDSME", "NATIONALUM",
        "NMDC", "SAIL", "TATASTEEL", "VEDL", "WELCORP",
    ],
    "NIFTY PHARMA": [
        "ABBOTINDIA", "AJANTPHARM", "ALKEM", "AUROPHARMA", "BIOCON",
        "CIPLA", "DIVISLAB", "DRREDDY", "GLAND", "GLENMARK",
        "GRANULES", "IPCALAB", "JBCHEPHARM", "LAURUSLABS", "LUPIN",
        "MANKIND", "NATCOPHARM", "SUNPHARMA", "TORNTPHARM", "ZYDUSLIFE",
    ],
    "NIFTY Reality": [
        "ANANTRAJ", "BRIGADE", "DLF", "GODREJPROP", "LODHA",
        "OBEROIRLTY", "PHOENIXLTD", "PRESTIGE", "RAYMOND", "SOBHA",
    ],
    "All F&O": [
        "360ONE", "ABB", "APLAPOLLO", "AUBANK", "ACUTAAS",
        "ADANIENSOL", "ADANIENT", "ADANIGREEN", "ADANIPORTS", "ADANIPOWER",
        "ALKEM", "AMBER", "AMBUJACEM", "ANGELONE", "APL",
        "APOLLOHOSP", "ASHOKLEY", "ASIANPAINT", "ASTRAL", "Aurobindo",
        "AXISBANK", "BAJAJ-AUTO", "BAJAJFINSV", "BAJAJHLDNG", "BAJFINANCE",
        "BANDHANBNK", "BANKBARODA", "BANKINDIA", "BDL", "BEL",
        "BHARATFORG", "BHARTIARTL", "BHEL", "BIOCON", "BLUESTARCO",
        "BOSCHLTD", "BPCL", "BRITANNIA", "BSE", "CAMS",
        "CANBK", "CDSL", "CGPOWER", "CHOLAFIN", "CIPLA",
        "COALINDIA", "COFORGE", "COLPAL", "CONCOR", "CROMPTON",
        "CUMMINSIND", "CYIENT", "DABUR", "DALBHARAT", "DELHIVERY",
        "DIVISLAB", "DIXON", "DLF", "DMART", "DRREDDY",
        "EICHERMOT", "ETERNAL", "EXIDEIND", "FEDERALBNK", "FORTIS",
        "GAIL", "GLENMARK", "GMRAIRPORT", "GODREJCP", "GODREJPROP",
        "GRASIM", "HAL", "HAVELLS", "HCLTECH", "HDFCAMC",
        "HDFCBANK", "HDFCLIFE", "HEROMOTOCO", "HFCL", "HINDALCO",
        "HINDPETRO", "HINDUNILVR", "HINDZINC", "HUDCO", "ICICIBANK",
        "ICICIGI", "ICICIPRULI", "IDEA", "IDFCFIRSTB", "IEX",
        "IGL", "IIFL", "INDHOTEL", "INDIANB", "INDIGO",
        "INDUSINDBK", "INDUSTOWER", "INFY", "INOXWIND", "IOC",
        "IRCTC", "IREDA", "IRFC", "ITC", "JIOFIN",
        "JINDALSTEL", "JSWENERGY", "JSWSTEEL", "JUBLFOOD", "KALYANKJIL",
        "KAYNES", "KEI", "KFINTECH", "KOTAKBANK", "KPITTECH",
        "LAURUSLABS", "LICHSGFIN", "LICI", "LODHA", "LT",
        "LTF", "LTIM", "LUPIN", "M&M", "MANAPPURAM",
        "MANKIND", "MARICO", "MARUTI", "MAXHEALTH", "MAZDOCK",
        "MCX", "MFSL", "MOTHERSON", "MPHASIS", "MUTHOOTFIN",
        "NATIONALUM", "NAUKRI", "NBCC", "NCC", "NESTLEIND",
        "NHPC", "NMDC", "NTPC", "NUVAMA", "NYKAA",
        "OBEROIRLTY", "OFSS", "OIL", "ONGC", "PAGEIND",
        "PATANJALI", "PAYTM", "PCBL", "PERSISTENT", "PETRONET",
        "PFC", "PGEL", "PHOENIXLTD", "PIDILITIND", "PIIND",
        "PNB", "PNBHOUSING", "POLICYBZR", "POLYCAB", "POWERGRID",
        "PRESTIGE", "RBLBANK", "RECLTD", "RELIANCE", "RVNL",
        "SAIL", "SAMMAANCAP", "SBICARD", "SBILIFE", "SBIN",
        "SHREECEM", "SHRIRAMFIN", "SIEMENS", "SOLARINDS", "SONACOMS",
        "SRF", "SUNPHARMA", "SUPREMEIND", "SUZLON", "SWIGGY",
        "SYNGENE", "TATACONSUM", "TATAELXSI", "TATAPOWER", "TATASTEEL",
        "TATATECH", "TCS", "TECHM", "TIINDIA", "TITAN",
        "TMPV", "TORNTPHARM", "TORNTPOWER", "TRENT", "TRIDENT",
        "TVSMOTOR", "ULTRACEMCO", "UNIONBANK", "UNITDSPR", "UNOMINDA",
        "UPL", "VBL", "VEDL", "VOLTAS", "WIPRO",
        "YESBANK", "ZYDUSLIFE",
    ],
}

# Normalize case & fix any mixed-case symbol from the Excel export
UNIVERSES["All F&O"] = [s.upper() for s in UNIVERSES["All F&O"]]

# Timeframe Mapping for Upstox V3 API
TIMEFRAMES = {
    "5 min": ("minutes", "5"),
    "15 min": ("minutes", "15"),
    "30 min": ("minutes", "30"),
    "1 hour": ("hours", "1"),
}

# Automatically load & cache Upstox NSE Equity instrument keys once per day (JSON master)
@st.cache_data(ttl=86400)
def load_nse_instrument_map():
    url = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"
    df = pd.read_json(url)
    eq_df = df[(df["segment"] == "NSE_EQ") & (df["instrument_type"] == "EQ")]
    return dict(zip(eq_df["trading_symbol"].str.upper().str.strip(), eq_df["instrument_key"]))

# Sidebar Controls
st.sidebar.header("Screener Settings")
access_token = st.sidebar.text_input(
    "Upstox Access Token",
    type="password",
    help="Paste your daily Upstox API Access Token here."
)
selected_universe = st.sidebar.selectbox("Select Stock Universe", list(UNIVERSES.keys()))
selected_tf = st.sidebar.selectbox("Select Timeframe", list(TIMEFRAMES.keys()))
min_gap_pct = st.sidebar.number_input("Minimum Gap %", min_value=0.1, max_value=10.0, value=1.0, step=0.1)
atr_period = st.sidebar.number_input("ATR Period", min_value=5, max_value=50, value=14, step=1)

def fetch_candles(instrument_key, unit, interval, token):
    encoded_key = instrument_key.replace("|", "%7C")
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    # 1. Today's intraday candles (Upstox V3)
    intra_url = f"https://api.upstox.com/v3/historical-candle/intraday/{encoded_key}/{unit}/{interval}"
    r_intra = requests.get(intra_url, headers=headers)

    # 2. Recent historical intraday candles (for accurate ATR even early in the day)
    to_date = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d")
    hist_intra_url = f"https://api.upstox.com/v3/historical-candle/{encoded_key}/{unit}/{interval}/{to_date}/{from_date}"
    r_hist = requests.get(hist_intra_url, headers=headers)

    # 3. Previous day's daily close
    daily_url = f"https://api.upstox.com/v3/historical-candle/{encoded_key}/days/1/{to_date}/{from_date}"
    r_daily = requests.get(daily_url, headers=headers)

    intra_data = r_intra.json().get("data", {}).get("candles", []) if r_intra.status_code == 200 else []
    hist_data = r_hist.json().get("data", {}).get("candles", []) if r_hist.status_code == 200 else []
    daily_data = r_daily.json().get("data", {}).get("candles", []) if r_daily.status_code == 200 else []

    return intra_data, hist_data, daily_data

def calculate_vwap(today_candles):
    """Calculates intraday cumulative VWAP from chronologically ordered candles."""
    cum_pv = 0.0
    cum_vol = 0.0
    for c in today_candles:
        high, low, close, vol = c[2], c[3], c[4], c[5]
        typical_price = (high + low + close) / 3.0
        cum_pv += typical_price * vol
        cum_vol += vol
    return (cum_pv / cum_vol) if cum_vol > 0 else None

def calculate_atr(all_candles, period=14):
    """Calculates Wilder's/RMA ATR from chronologically ordered candles."""
    if len(all_candles) < period + 1:
        return None
    df = pd.DataFrame(
        all_candles,
        columns=["ts", "open", "high", "low", "close", "volume", "oi"][:len(all_candles[0])]
    )
    prev_close = df["close"].shift(1)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - prev_close).abs()
    tr3 = (df["low"] - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / period, adjust=False).mean()
    return float(atr.iloc[-1])

if st.button("Run Screener"):
    if not access_token:
        st.error("Please enter your Upstox Access Token in the left sidebar.")
    else:
        with st.spinner("Loading Upstox NSE instrument mapping..."):
            inst_map = load_nse_instrument_map()

        symbols = UNIVERSES[selected_universe]
        unit, interval = TIMEFRAMES[selected_tf]

        results = []
        skipped = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        for idx, symbol in enumerate(symbols):
            status_text.text(f"Scanning {symbol} ({idx + 1}/{len(symbols)})...")
            key = inst_map.get(symbol.upper())

            if not key:
                skipped.append(symbol)
                progress_bar.progress((idx + 1) / len(symbols))
                continue

            intra_candles, hist_candles, daily_candles = fetch_candles(key, unit, interval, access_token)

            if intra_candles and daily_candles:
                intra_candles.reverse()

                if len(intra_candles) >= 2:
                    today_str = intra_candles[0][0][:10]

                    prev_close = None
                    for dc in daily_candles:
                        if dc[0][:10] < today_str:
                            prev_close = dc[4]
                            break

                    if prev_close:
                        c1 = intra_candles[0]
                        c2 = intra_candles[1]
                        latest_price = intra_candles[-1][4]

                        c1_open, c1_high, c1_low, c1_close = c1[1], c1[2], c1[3], c1[4]
                        c2_high, c2_low = c2[2], c2[3]

                        gap_pct = ((c1_open - prev_close) / prev_close) * 100

                        signal = None
                        if gap_pct >= min_gap_pct and (c1_close > c1_open) and (c2_high <= c1_high):
                            signal = "GAP UP (High Not Breached)"
                        elif gap_pct <= -min_gap_pct and (c1_close < c1_open) and (c2_low >= c1_low):
                            signal = "GAP DOWN (Low Not Breached)"

                        if signal:
                            vwap = calculate_vwap(intra_candles)
                            if vwap is not None:
                                vwap_status = "Above VWAP" if latest_price >= vwap else "Below VWAP"
                                vwap_val = round(vwap, 2)
                            else:
                                vwap_status = "N/A"
                                vwap_val = None

                            past_only = [c for c in hist_candles if c[0][:10] < today_str]
                            past_only.reverse()
                            combined_candles = past_only + intra_candles
                            atr_val = calculate_atr(combined_candles, period=int(atr_period))

                            results.append({
                                "Symbol": symbol,
                                "Signal": signal,
                                "Gap %": round(gap_pct, 2),
                                "Current Price": latest_price,
                                "VWAP Status": vwap_status,
                                "VWAP": vwap_val,
                                f"ATR ({int(atr_period)})": round(atr_val, 2) if atr_val is not None else None,
                                "Prev Close": prev_close,
                                "1st Open": c1_open,
                                "1st High": c1_high,
                                "1st Low": c1_low,
                                "1st Close": c1_close,
                                "2nd High": c2_high,
                                "2nd Low": c2_low,
                            })

            progress_bar.progress((idx + 1) / len(symbols))

        status_text.text("Scan Complete!")

        if skipped:
            st.caption(f"Symbols not found in Upstox EQ master: {', '.join(skipped)}")

        if results:
            st.success(f"Found {len(results)} matching stock(s)!")
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
        else:
            st.info(
                "No stocks matched your exact criteria today. Try running during market hours "
                "after at least 2 candles have formed, or adjust the Minimum Gap %."
            )
