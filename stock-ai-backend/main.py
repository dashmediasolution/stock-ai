from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models
import fetcher
from ai_engine import StockAI
from datetime import datetime, timedelta

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ai_brain = StockAI()

@app.get("/")
def root():
    return {"message": "F&O AI Backend is Live", "database": "Neon Connected"}

@app.get("/stock/{ticker}")
def get_stock(ticker: str, db: Session = Depends(get_db)):
    ticker = ticker.upper()
    db_stock = db.query(models.StockMetadata).filter(models.StockMetadata.symbol == ticker).first()
    
    # 1. PRE-DEFINE VARIABLES (Fixes Pylance Undefined errors)
    predicted_price = 0
    annualized_vol = 0.2
    fo_signal = "NEUTRAL"
    strategy = "HOLD / MONITOR"
    source = "no_data_available"
    
    try:
        # 2. FETCH DATA
        metadata, price_df, chart_history, option_chain = fetcher.get_hybrid_data(ticker)
        
        if price_df is None or price_df.empty:
            print(f"🚫 DATA ALERT: No price data for {ticker}. Aborting.")
            return {
                "symbol": ticker, 
                "source": "no_data_available", 
                "currency": "$",
                "chart_history": [],
                "option_chain": [],
                "market_data": {"current_price": 0, "iv": None, "pcr": None, "oi": 0}, 
                "fo_analysis": {
                    "predicted_target": 0, 
                    "forecasted_volatility": "0%", 
                    "signal": "N/A", 
                    "recommended_strategy": "WAITING FOR API"
                }
            }

        # 3. SET CORE VALUES
        current_price = metadata["current_price"]
        predicted_price = current_price # Default if AI fails
        source = "live_exchange_data" if metadata.get("pcr") else "no_data_available"

        # 4. AI TRAINING & DB LOGIC
        # Check if we need to train (e.g., if data in DB is older than 24h)
        is_fresh = False
        if db_stock and db_stock.last_trained_at:
            if datetime.now() - db_stock.last_trained_at.replace(tzinfo=None) < timedelta(hours=24):
                is_fresh = True

        if not is_fresh:
            print(f"--- Running AI Training for {ticker} ---")
            ai_brain.train_model(price_df)
            predicted_price, annualized_vol = ai_brain.predict_fo_metrics(price_df)
            
            # DB Upsert
            if not db_stock:
                db_stock = models.StockMetadata(
                    symbol=ticker,
                    current_price=current_price,
                    put_call_ratio=metadata.get("pcr") if metadata.get("pcr") else 0,
                    open_interest=metadata.get("oi") if metadata.get("oi") else 0,
                    last_predicted_price=predicted_price,
                    predicted_volatility=annualized_vol,
                    last_trained_at=datetime.now()
                )
                db.add(db_stock)
            else:
                db_stock.current_price = current_price
                db_stock.last_predicted_price = predicted_price
                db_stock.predicted_volatility = annualized_vol
                db_stock.last_trained_at = datetime.now()
            
            db.commit()
            db.refresh(db_stock)
        else:
            print(f"💾 Using Cached AI Metrics for {ticker}")
            predicted_price = db_stock.last_predicted_price
            annualized_vol = db_stock.predicted_volatility
            if source == "no_data_available":
                # Fallback to DB metrics if API failed for options
                source = "database_cached"

        # 5. STRATEGY ENGINE (Calculates fo_signal and strategy)
        price_change_pct = (predicted_price - current_price) / current_price if current_price > 0 else 0
        iv = metadata.get("iv") if metadata.get("iv") else 0

        if price_change_pct > 0.02:
            fo_signal = "BULLISH"
            strategy = "BUY CALL (CE)" if iv < 0.35 else "BULL CALL SPREAD"
        elif price_change_pct < -0.02:
            fo_signal = "BEARISH"
            strategy = "BUY PUT (PE)" if iv < 0.35 else "BEAR PUT SPREAD"

        print(f"🚀 OUT: {ticker} | Source: {source} | Signal: {fo_signal}")

        # 6. RETURN JSON
        return {
            "symbol": ticker,
            "currency": metadata.get("currency", "$"),
            "source": source,
            "chart_history": chart_history,
            "option_chain": option_chain,
            "market_data": {
                "current_price": round(current_price, 2),
                "iv": round(metadata["iv"], 4) if metadata.get("iv") else None,
                "pcr": round(metadata["pcr"], 2) if metadata.get("pcr") else None,
                "oi": metadata.get("oi") if metadata.get("oi") else 0
            },
            "fo_analysis": {
                "predicted_target": round(predicted_price, 2),
                "forecasted_volatility": f"{round(annualized_vol * 100, 2)}%",
                "signal": fo_signal if source != "no_data_available" else "N/A",
                "recommended_strategy": strategy if source != "no_data_available" else "INSUFFICIENT DATA"
            }
        }
        
    except Exception as e:
        print(f"🔥 BACKEND CRASH: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))