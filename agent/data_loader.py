"""Data loading and processing module for CFO Copilot."""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
from pathlib import Path


class DataLoader:
    """Handles loading and processing of financial CSV data."""
    
    def __init__(self, data_dir: str = "fixtures"):
        self.data_dir = Path(data_dir)
        self._actuals = None
        self._budget = None
        self._cash = None
        self._fx_rates = None
        
    def load_all_data(self) -> None:
        """Load all CSV files into memory."""
        self._actuals = self._load_csv("actuals.csv")
        self._budget = self._load_csv("budget.csv")
        self._cash = self._load_csv("cash.csv")
        self._fx_rates = self._load_csv("fx.csv")
        
        for df in [self._actuals, self._budget, self._cash]:
            if df is not None and 'month' in df.columns:
                df['month'] = pd.to_datetime(df['month'])
                
        if self._fx_rates is not None:
            self._fx_rates['month'] = pd.to_datetime(self._fx_rates['month'])
    
    def _load_csv(self, filename: str) -> Optional[pd.DataFrame]:
        """Load a single CSV file."""
        file_path = self.data_dir / filename
        try:
            return pd.read_csv(file_path)
        except FileNotFoundError:
            print(f"Warning: {filename} not found")
            return None
    
    def get_actuals(self) -> pd.DataFrame:
        """Get actuals data."""
        if self._actuals is None:
            self.load_all_data()
        return self._actuals.copy() if self._actuals is not None else pd.DataFrame()
    
    def get_budget(self) -> pd.DataFrame:
        """Get budget data."""
        if self._budget is None:
            self.load_all_data()
        return self._budget.copy() if self._budget is not None else pd.DataFrame()
    
    def get_cash(self) -> pd.DataFrame:
        """Get cash data."""
        if self._cash is None:
            self.load_all_data()
        return self._cash.copy() if self._cash is not None else pd.DataFrame()
    
    def get_fx_rates(self) -> pd.DataFrame:
        """Get FX rates data."""
        if self._fx_rates is None:
            self.load_all_data()
        return self._fx_rates.copy() if self._fx_rates is not None else pd.DataFrame()
    
    def convert_to_usd(self, df: pd.DataFrame, amount_col: str = 'amount') -> pd.DataFrame:
        """Convert amounts to USD using FX rates."""
        if df.empty or self._fx_rates is None:
            return df
            
        result = df.copy()
        
        fx_data = self._fx_rates[['month', 'currency', 'rate_to_usd']].copy()
        result = result.merge(fx_data, on=['month', 'currency'], how='left')
        
        result['amount_usd'] = result[amount_col] * result['rate_to_usd']
        result['amount_usd'] = result['amount_usd'].fillna(result[amount_col])
        
        return result
    
    def get_consolidated_data(self, data_type: str = 'actuals') -> pd.DataFrame:
        """Get consolidated data across all entities in USD."""
        if data_type == 'actuals':
            df = self.get_actuals()
        elif data_type == 'budget':
            df = self.get_budget()
        else:
            raise ValueError(f"Unknown data type: {data_type}")
        
        if df.empty:
            return df
            
        df_usd = self.convert_to_usd(df)
        consolidated = df_usd.groupby(['month', 'account_category'])['amount_usd'].sum().reset_index()
        consolidated.rename(columns={'amount_usd': 'amount'}, inplace=True)
        
        return consolidated
    
    def get_date_range(self) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
        """Get the date range of available data."""
        all_dates = []
        
        for df in [self._actuals, self._budget, self._cash]:
            if df is not None and 'month' in df.columns:
                all_dates.extend(df['month'].tolist())
        
        if not all_dates:
            return None, None
            
        return min(all_dates), max(all_dates)
    
    def convert_usd_to_currency(self, amount_usd: float, target_currency: str, month: str) -> float:
        """Convert USD amount to target currency using FX rates for specific month."""
        if target_currency == 'USD':
            return amount_usd
        
        if self._fx_rates is None:
            return amount_usd
        
        month_dt = pd.to_datetime(month)
        fx_rate_row = self._fx_rates[
            (self._fx_rates['month'] == month_dt) &
            (self._fx_rates['currency'] == target_currency)
        ]
        
        if fx_rate_row.empty:
            available_rates = self._fx_rates[self._fx_rates['currency'] == target_currency]
            if not available_rates.empty:
                closest_idx = (available_rates['month'] - month_dt).abs().idxmin()
                fx_rate = available_rates.loc[closest_idx, 'rate_to_usd']
            else:
                return amount_usd
        else:
            fx_rate = fx_rate_row.iloc[0]['rate_to_usd']
        
        return amount_usd / fx_rate if fx_rate != 0 else amount_usd
    
    def get_currency_symbol(self, currency: str) -> str:
        """Get currency symbol for display."""
        from .emojis import EURO
        symbols = {
            'USD': '$',
            'EUR': EURO
        }
        return symbols.get(currency, currency)