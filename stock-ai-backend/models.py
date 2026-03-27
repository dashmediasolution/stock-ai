from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from datetime import datetime
from database import Base

class StockMetadata(Base):
    __tablename__ = "stock_metadata"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, unique=True, index=True)
    name = Column(String)
    
    # F&O Specific Columns
    current_price = Column(Float)
    last_predicted_price = Column(Float)
    predicted_volatility = Column(Float) # How much the stock will "swing"
    open_interest = Column(Float)        # Total active contracts
    put_call_ratio = Column(Float)       # Sentiment indicator
    implied_volatility = Column(Float)   # Market's expectation of risk
    
    last_trained_at = Column(DateTime, default=datetime.now)