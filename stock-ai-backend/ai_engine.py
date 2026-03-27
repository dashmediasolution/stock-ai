import numpy as np
import tensorflow as tf
from tensorflow import keras
from keras._tf_keras.keras.layers import LSTM, Dense, Dropout, Input
from keras._tf_keras.keras.models import Sequential
from keras._tf_keras.keras.callbacks import EarlyStopping
from sklearn.preprocessing import MinMaxScaler

class StockAI:
    def __init__(self):
        # Using a dedicated scaler for Price normalization
        self.price_scaler = MinMaxScaler(feature_range=(0, 1))
        self.model = None

    def prepare_data(self, data, lookback=60):
        """
        Prepares sequences for LSTM and calculates annualized volatility for F&O.
        """
        # 1. Prepare Price Data
        prices = data['Close'].values.reshape(-1, 1)
        scaled_prices = self.price_scaler.fit_transform(prices)
        
        # 2. Calculate Log Returns for Volatility (Standard in Derivatives math)
        data['Log_Returns'] = np.log(data['Close'] / data['Close'].shift(1))
        
        x, y_price, y_vol = [], [], []
        
        for i in range(lookback, len(scaled_prices)):
            # Input sequence: Last 60 days
            x.append(scaled_prices[i-lookback:i, 0])
            
            # Target 1: Next day's price
            y_price.append(scaled_prices[i, 0])
            
            # Target 2: Historical Volatility (Annualized)
            # Standard Deviation of returns over last 10 sessions * sqrt(trading days)
            vol = data['Log_Returns'].iloc[i-10:i].std() * np.sqrt(252)
            y_vol.append(vol if not np.isnan(vol) else 0)
            
        return np.array(x), np.array(y_price), np.array(y_vol)

    def train_model(self, data):
        """
        Trains the Deep Learning model on price patterns.
        """
        x_train, y_price, _ = self.prepare_data(data)
        x_train = np.reshape(x_train, (x_train.shape[0], x_train.shape[1], 1))
        
        # Modern Keras 3 Functional-style Sequential Architecture
        self.model = Sequential([
            Input(shape=(x_train.shape[1], 1)),
            LSTM(units=64, return_sequences=True), 
            Dropout(0.3),
            LSTM(units=64, return_sequences=False),
            Dropout(0.3),
            Dense(units=32, activation='relu'),
            Dense(units=1) # Predicting the normalized price point
        ])

        self.model.compile(optimizer='adam', loss='mean_squared_error')
        
        # Stops training early if the model stops improving
        early_stop = EarlyStopping(monitor='loss', patience=3, restore_best_weights=True)

        self.model.fit(
            x_train, 
            y_price, 
            epochs=25, 
            batch_size=32, 
            callbacks=[early_stop], 
            verbose=0
        )
        
        return "F&O Prediction Model Trained Successfully"

    def predict_fo_metrics(self, data):
        """
        Returns standard Python floats for Database compatibility.
        Fixes the 'np.float64' SQL error.
        """
        if self.model is None:
            return None, None
        
        # Get the most recent 60 days for prediction
        last_60_days = data['Close'].values[-60:].reshape(-1, 1)
        last_60_days_scaled = self.price_scaler.transform(last_60_days)
        
        X_test = np.reshape(np.array([last_60_days_scaled]), (1, 60, 1))
        prediction = self.model.predict(X_test, verbose=0)
        
        # --- CRITICAL FIX: Cast NumPy float64 to standard Python float ---
        predicted_price = float(self.price_scaler.inverse_transform(prediction)[0][0])
        
        # Calculate current annualized volatility for strategy selection
        # (Standard deviation of last 10 days of returns)
        recent_vol = data['Close'].pct_change().iloc[-10:].std() * np.sqrt(252)
        
        # Convert NumPy float to Python float to prevent SQL errors
        return predicted_price, float(recent_vol) if not np.isnan(recent_vol) else 0.0