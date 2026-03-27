import time
import requests
import pandas as pd
import yfinance as yf
from nselib import capital_market
from alpha_vantage.timeseries import TimeSeries

# Replace with your key
ALPHA_VANTAGE_KEY = "YOUR_API_KEY"

def get_chart(price_df):
    if price_df is None or price_df.empty:
        return []
    # Alpha Vantage returns '4. close', yfinance returns 'Close'
    col = 'Close' if 'Close' in price_df.columns else '4. close'
    chart_df = price_df.tail(30)
    return [{"time": d.strftime('%b %d'), "price": round(float(v), 2)} 
            for d, v in chart_df[col].items()]

def get_hybrid_data(ticker_symbol):
    print(f"\n🔍 --- STRICTURE FETCH: {ticker_symbol} ---")
    ticker_symbol = ticker_symbol.upper()
    
    is_nse = ticker_symbol.endswith('.NS') or ticker_symbol.endswith('.BO')
    currency = "₹" if is_nse else "$"
    
    metadata = {"currency": currency, "current_price": None, "pcr": None, "oi": None, "iv": None}
    option_chain_list = []
    price_df = pd.DataFrame()

    try:
        # --- PHASE 1: PRICE DATA ---
        if not is_nse:
            print(f"🏛️ Alpha Vantage: Fetching Adjusted Price for {ticker_symbol}")
            ts = TimeSeries(key=ALPHA_VANTAGE_KEY, output_format='pandas')
            # Using get_daily_adjusted as per 'Trending' docs
            price_df, _ = ts.get_daily_adjusted(symbol=ticker_symbol, outputsize='compact')
            price_df = price_df.sort_index(ascending=True)

            # FIX: Rename columns so AI Engine doesn't crash
            price_df = price_df.rename(columns={
                '1. open': 'Open', '2. high': 'High', '3. low': 'Low',
                '4. close': 'Close', '5. adjusted close': 'Adj_Close', '6. volume': 'Volume'
            })
            current_price = float(price_df['Close'].iloc[-1])
        else:
            print(f"🇮🇳 YFinance: Fetching NSE Price for {ticker_symbol}")
            stock = yf.Ticker(ticker_symbol)
            price_df = stock.history(period="1y")
            current_price = float(price_df['Close'].iloc[-1])

        metadata["current_price"] = current_price

        # --- MANDATORY DELAY (AV 1-second rule) ---
        if not is_nse: time.sleep(1.5)

        # --- PHASE 2: OPTIONS DATA ---
        if is_nse:
            nse_symbol = ticker_symbol.split('.')[0]
            print(f"🌐 NSELib: Fetching direct exchange data for {nse_symbol}")
            raw_opt = capital_market.equity_derivative_options(nse_symbol)
            if not raw_opt.empty:
                for _, row in raw_opt.iterrows():
                    if current_price * 0.9 <= row['strikePrice'] <= current_price * 1.1:
                        option_chain_list.append({
                            "strike": row['strikePrice'],
                            "CE_price": row['CE_lastPrice'], "CE_vol": row['CE_totalTradedVolume'],
                            "PE_price": row['PE_lastPrice'], "PE_vol": row['PE_totalTradedVolume']
                        })
                # Calculate PCR from nselib
                c_oi = raw_opt['CE_openInterest'].sum()
                p_oi = raw_opt['PE_openInterest'].sum()
                metadata["oi"] = int(c_oi + p_oi)
                metadata["pcr"] = round(p_oi / c_oi, 2) if c_oi > 0 else None
        else:
            # US Options: AV Free Tier is locked, use yfinance backup
            print(f"📡 Backup Feed: Fetching US Options for {ticker_symbol}")
            stock_backup = yf.Ticker(ticker_symbol)
            expiries = stock_backup.options
            if expiries:
                opt = stock_backup.option_chain(expiries[0])
                calls = opt.calls[['strike', 'lastPrice', 'volume', 'openInterest']].rename(
                    columns={'lastPrice': 'CE_price', 'volume': 'CE_vol', 'openInterest': 'CE_oi'})
                puts = opt.puts[['strike', 'lastPrice', 'volume', 'openInterest']].rename(
                    columns={'lastPrice': 'PE_price', 'volume': 'PE_vol', 'openInterest': 'PE_oi'})
                
                merged = pd.merge(calls, puts, on='strike')
                merged = merged[(merged['strike'] >= current_price * 0.9) & (merged['strike'] <= current_price * 1.1)]
                option_chain_list = merged.to_dict(orient='records')
                
                metadata["oi"] = int(opt.calls['openInterest'].sum() + opt.puts['openInterest'].sum())
                metadata["pcr"] = round(opt.puts['openInterest'].sum() / opt.calls['openInterest'].sum(), 2)
                metadata["iv"] = opt.calls['impliedVolatility'].median()

    except Exception as e:
        print(f"❌ SYSTEM FETCH ERROR: {e}")

    return metadata, price_df, get_chart(price_df), option_chain_list