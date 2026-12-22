import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Upstox Gap Screener", layout="wide")

st.title("Upstox Gap Up / Gap Down Screener")
st.write("Screens stocks with >=1% gap where the 1st candle matches the gap direction and the 2nd candle does not breach its High (for Gap Up) or Low (for Gap Down).")

# Stock Universes (NSE Instrument Keys for Upstox)
UNIVERSES = {
    "Nifty 50 (Sample Top 15)": {
        "RELIANCE": "NSE_EQ|INE002A01018",
        "TCS": "NSE_EQ|INE467B01029",
        "HDFCBANK": "NSE_EQ|INE040A01034",
        "INFY": "NSE_EQ|INE009A01021",
        "ICICIBANK": "NSE_EQ|INE090A01021",
        "SBIN": "NSE_EQ|INE062A01020",
        "BHARTIARTL": "NSE_EQ|INE397D01024",
        "ITC": "NSE_EQ|INE154A01025",
        "KOTAKBANK": "NSE_EQ|INE237A01028",
        "LT": "NSE_EQ|INE018A01030",
        "AXISBANK": "NSE_EQ|INE238A01034",
        "MARUTI": "NSE_EQ|INE585B01010",
        "SUNPHARMA": "NSE_EQ|INE044A01036",
        "TATAMOTORS": "NSE_EQ|INE155A01022",
        "TITAN": "NSE_EQ|INE280A01028"
    },
    "Nifty IT": {
        "TCS": "NSE_EQ|INE467B01029",
        "INFY": "NSE_EQ|INE009A01021",
        "HCLTECH": "NSE_EQ|INE860A01027",
        "WIPRO": "NSE_EQ|INE075A01022",
        "TECHM": "NSE_EQ|INE669C01036",
        "LTIM": "NSE_EQ|INE214T01019",
        "PERSISTENT": "NSE_EQ|INE262H01021",
        "COFORGE": "NSE_EQ|INE591G01017",
        "MPHASIS": "NSE_EQ|INE356A01018",
        "LTTS": "NSE_EQ|INE010V01017"
    },
    "Nifty Bank": {
        "HDFCBANK": "NSE_EQ|INE040A01034",
        "ICICIBANK": "NSE_EQ|INE090A01021",
        "SBIN": "NSE_EQ|INE062A01020",
        "KOTAKBANK": "NSE_EQ|INE237A01028",
        "AXISBANK": "NSE_EQ|INE238A01034",
        "INDUSINDBK": "NSE_EQ|INE095A01012",
        "BANKBARODA": "NSE_EQ|INE028A01039",
        "PNB": "NSE_EQ|INE160A01022",
        "AUBANK": "NSE_EQ|INE949L01017",
        "FEDERALBNK": "NSE_EQ|INE171A01029"
    }
}

# Timeframe Mapping for Upstox V3 API
TIMEFRAMES = {
    "5 min": ("minutes", "5"),
    "15 min": ("minutes", "15"),
    "30 min": ("minutes", "30"),
    "1 hour": ("hours", "1")
}

# Sidebar Controls
st.sidebar.header("Screener Settings")
access_token = st.sidebar.text_input("Upstox Access Token", type="password", help="Paste your daily Upstox API Access Token here.")
selected_universe = st.sidebar.selectbox("Select Stock Universe", list(UNIVERSES.keys()))
selected_tf = st.sidebar.selectbox("Select Timeframe", list(TIMEFRAMES.keys()))
min_gap_pct = st.sidebar.number_input("Minimum Gap %", min_value=0.1, max_value=10.0, value=1.0, step=0.1)

def fetch_candles(instrument_key, unit, interval, token):
    encoded_key = instrument_key.replace("|", "%7C")
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}"
    }
    
    # Fetch today's intraday candles (Upstox V3)
    intraday_url = f"https://api.upstox.com/v3/historical-candle/intraday/{encoded_key}/{unit}/{interval}"
    r_intra = requests.get(intraday_url, headers=headers)
    
    # Fetch previous day's daily close
    to_date = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    daily_url = f"https://api.upstox.com/v3/historical-candle/{encoded_key}/days/1/{to_date}/{from_date}"
    r_daily = requests.get(daily_url, headers=headers)
    
    if r_intra.status_code != 200 or r_daily.status_code != 200:
        return None, None
        
    intra_data = r_intra.json().get("data", {}).get("candles", [])
    daily_data = r_daily.json().get("data", {}).get("candles", [])
    
    return intra_data, daily_data

if st.button("Run Screener"):
    if not access_token:
        st.error("Please enter your Upstox Access Token in the left sidebar.")
    else:
        stocks = UNIVERSES[selected_universe]
        unit, interval = TIMEFRAMES[selected_tf]
        
        results = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for idx, (symbol, key) in enumerate(stocks.items()):
            status_text.text(f"Scanning {symbol}...")
            intra_candles, daily_candles = fetch_candles(key, unit, interval, access_token)
            
            if intra_candles and daily_candles:
                # Upstox returns newest candle first, so reverse intraday to get 1st and 2nd candle of the day
                intra_candles.reverse()
                
                if len(intra_candles) >= 2:
                    # Today's date string
                    today_str = intra_candles[0][0][:10]
                    
                    # Find yesterday's close (most recent daily candle strictly before today)
                    prev_close = None
                    for dc in daily_candles:
                        if dc[0][:10] < today_str:
                            prev_close = dc[4]
                            break
                            
                    if prev_close:
                        c1 = intra_candles[0] # [timestamp, open, high, low, close, volume]
                        c2 = intra_candles[1]
                        
                        c1_open, c1_high, c1_low, c1_close = c1[1], c1[2], c1[3], c1[4]
                        c2_high, c2_low = c2[2], c2[3]
                        
                        gap_pct = ((c1_open - prev_close) / prev_close) * 100
                        
                        # Rule 1: Gap Up >= 1%, Green 1st Candle, 2nd High <= 1st High
                        if gap_pct >= min_gap_pct and (c1_close > c1_open) and (c2_high <= c1_high):
                            results.append({
                                "Symbol": symbol,
                                "Signal": "GAP UP (High Not Breached)",
                                "Gap %": round(gap_pct, 2),
                                "Prev Close": prev_close,
                                "1st Open": c1_open,
                                "1st High": c1_high,
                                "1st Close": c1_close,
                                "2nd High": c2_high
                            })
                        # Rule 2: Gap Down <= -1%, Red 1st Candle, 2nd Low >= 1st Low
                        elif gap_pct <= -min_gap_pct and (c1_close < c1_open) and (c2_low >= c1_low):
                            results.append({
                                "Symbol": symbol,
                                "Signal": "GAP DOWN (Low Not Breached)",
                                "Gap %": round(gap_pct, 2),
                                "Prev Close": prev_close,
                                "1st Open": c1_open,
                                "1st Low": c1_low,
                                "1st Close": c1_close,
                                "2nd Low": c2_low
                            })
                            
            progress_bar.progress((idx + 1) / len(stocks))
            
        status_text.text("Scan Complete!")
        
        if results:
            st.success(f"Found {len(results)} matching stock(s)!")
            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No stocks matched your exact criteria today. Try running during market hours after at least 2 candles have formed, or adjust the Minimum Gap %.")