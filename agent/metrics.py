"""Financial metrics calculation module for CFO Copilot."""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from .data_loader import DataLoader


class FinancialMetrics:
    """Calculates financial metrics from loaded data."""
    
    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
    
    def get_revenue(self, month: Optional[str] = None, data_type: str = 'actuals') -> Dict:
        """Get revenue data for specified month or all months."""
        df = self.data_loader.get_consolidated_data(data_type)
        
        if df.empty:
            return {'error': 'No data available'}
        
        # Filter for revenue
        revenue_df = df[df['account_category'] == 'Revenue'].copy()
        
        if month:
            month_dt = pd.to_datetime(month)
            revenue_df = revenue_df[revenue_df['month'] == month_dt]
        
        if revenue_df.empty:
            return {'error': f'No revenue data found for {month or "any period"}'}
        
        # Sort by month
        revenue_df = revenue_df.sort_values('month')
        
        return {
            'data': revenue_df,
            'total': revenue_df['amount'].sum(),
            'monthly': revenue_df.set_index('month')['amount'].to_dict()
        }
    
    def get_revenue_vs_budget(self, month: Optional[str] = None, months: Optional[int] = None) -> Dict:
        """Compare actual revenue vs budget."""
        actual_revenue = self.get_revenue(month, 'actuals')
        budget_revenue = self.get_revenue(month, 'budget')
        
        if 'error' in actual_revenue or 'error' in budget_revenue:
            return {'error': 'Missing revenue data for comparison'}
        
        if month:
            actual_total = actual_revenue['total']
            budget_total = budget_revenue['total']
            variance = actual_total - budget_total
            variance_pct = (variance / budget_total * 100) if budget_total != 0 else 0
            
            return {
                'month': month,
                'actual': actual_total,
                'budget': budget_total,
                'variance': variance,
                'variance_pct': variance_pct
            }
        else:
            # Compare all months or filter by months parameter
            actual_monthly = actual_revenue['monthly']
            budget_monthly = budget_revenue['monthly']
            
            comparison = []
            all_months = set(actual_monthly.keys()) | set(budget_monthly.keys())
            
            # Filter by months if specified
            if months:
                latest_date = max(all_months) if all_months else None
                if latest_date:
                    start_date = latest_date - pd.DateOffset(months=months-1)
                    all_months = {m for m in all_months if m >= start_date}
            
            for month_dt in all_months:
                actual = actual_monthly.get(month_dt, 0)
                budget = budget_monthly.get(month_dt, 0)
                variance = actual - budget
                variance_pct = (variance / budget * 100) if budget != 0 else 0
                
                comparison.append({
                    'month': month_dt,
                    'actual': actual,
                    'budget': budget,
                    'variance': variance,
                    'variance_pct': variance_pct
                })
            
            result = {'comparison': sorted(comparison, key=lambda x: x['month'])}
            
            # Add period information if months filter was applied
            if months:
                result['period_months'] = months
                result['filtered'] = True
            
            return result
    
    def get_gross_margin(self, months: Optional[int] = None) -> Dict:
        """Calculate gross margin percentage: (Revenue - COGS) / Revenue."""
        df = self.data_loader.get_consolidated_data('actuals')
        
        if df.empty:
            return {'error': 'No data available'}
        
        if months:
            latest_date = df['month'].max()
            start_date = latest_date - pd.DateOffset(months=months-1)
            df = df[df['month'] >= start_date]
        
        revenue_df = df[df['account_category'] == 'Revenue'].groupby('month')['amount'].sum()
        cogs_df = df[df['account_category'] == 'COGS'].groupby('month')['amount'].sum()
        
        gross_margin_data = []
        for month in revenue_df.index:
            revenue = revenue_df.get(month, 0)
            cogs = cogs_df.get(month, 0)
            gross_profit = revenue - cogs
            gross_margin_pct = (gross_profit / revenue * 100) if revenue != 0 else 0
            
            gross_margin_data.append({
                'month': month,
                'revenue': revenue,
                'cogs': cogs,
                'gross_profit': gross_profit,
                'gross_margin_pct': gross_margin_pct
            })
        
        gross_margin_data.sort(key=lambda x: x['month'])
        
        avg_margin = np.mean([item['gross_margin_pct'] for item in gross_margin_data]) if gross_margin_data else 0
        
        return {
            'data': gross_margin_data,
            'average_margin_pct': avg_margin,
            'period_months': months or len(gross_margin_data)
        }
    
    def get_opex_breakdown(self, month: Optional[str] = None, months: Optional[int] = None) -> Dict:
        """Get operating expenses breakdown by category."""
        df = self.data_loader.get_consolidated_data('actuals')
        
        if df.empty:
            return {'error': 'No data available'}
        
        opex_df = df[df['account_category'].str.startswith('Opex:')].copy()
        
        if month:
            month_dt = pd.to_datetime(month)
            opex_df = opex_df[opex_df['month'] == month_dt]
        elif months:
            latest_date = opex_df['month'].max()
            start_date = latest_date - pd.DateOffset(months=months-1)
            opex_df = opex_df[opex_df['month'] >= start_date]
        
        if opex_df.empty:
            return {'error': f'No Opex data found for {month or f"last {months} months" if months else "any period"}'}
        
        if month:
            breakdown = opex_df.groupby('account_category')['amount'].sum().to_dict()
            total_opex = sum(breakdown.values())
            
            return {
                'month': month,
                'breakdown': breakdown,
                'total': total_opex
            }
        else:
            monthly_breakdown = opex_df.groupby(['month', 'account_category'])['amount'].sum().unstack(fill_value=0)
            total_by_month = monthly_breakdown.sum(axis=1).to_dict()
            
            result = {
                'monthly_breakdown': monthly_breakdown.to_dict(),
                'monthly_totals': total_by_month
            }
            
            if months:
                result['period_months'] = months
                result['filtered'] = True
            
            return result
    
    def get_ebitda(self, month: Optional[str] = None, months: Optional[int] = None) -> Dict:
        """Calculate EBITDA proxy: Revenue - COGS - Opex."""
        df = self.data_loader.get_consolidated_data('actuals')
        
        if df.empty:
            return {'error': 'No data available'}
        
        if month:
            month_dt = pd.to_datetime(month)
            df = df[df['month'] == month_dt]
        elif months:
            latest_date = df['month'].max()
            start_date = latest_date - pd.DateOffset(months=months-1)
            df = df[df['month'] >= start_date]
        
        ebitda_data = []
        for month_date in df['month'].unique():
            month_data = df[df['month'] == month_date]
            
            revenue = month_data[month_data['account_category'] == 'Revenue']['amount'].sum()
            cogs = month_data[month_data['account_category'] == 'COGS']['amount'].sum()
            opex = month_data[month_data['account_category'].str.startswith('Opex:')]['amount'].sum()
            
            ebitda = revenue - cogs - opex
            ebitda_margin = (ebitda / revenue * 100) if revenue != 0 else 0
            
            ebitda_data.append({
                'month': month_date,
                'revenue': revenue,
                'cogs': cogs,
                'opex': opex,
                'ebitda': ebitda,
                'ebitda_margin_pct': ebitda_margin
            })
        
        ebitda_data.sort(key=lambda x: x['month'])
        
        result = {
            'data': ebitda_data,
            'total_ebitda': sum(item['ebitda'] for item in ebitda_data),
            'period_months': len(ebitda_data)
        }
        
        if month:
            result['single_month'] = month
            
        return result
    
    def get_cash_runway(self) -> Dict:
        """Calculate cash runway: current cash / average monthly burn (last 3 months)."""
        cash_df = self.data_loader.get_cash()
        
        if cash_df.empty:
            return {'error': 'No cash data available'}
        
        latest_cash = cash_df.loc[cash_df['month'].idxmax(), 'cash_usd']
        
        ebitda_result = self.get_ebitda(months=3)
        
        if 'error' in ebitda_result:
            return {'error': 'Cannot calculate burn rate - no financial data'}
        
        monthly_ebitdas = [item['ebitda'] for item in ebitda_result['data']]
        avg_monthly_ebitda = np.mean(monthly_ebitdas) if monthly_ebitdas else 0
        
        if avg_monthly_ebitda >= 0:
            return {
                'current_cash': latest_cash,
                'avg_monthly_ebitda': avg_monthly_ebitda,
                'runway_months': float('inf'),
                'status': 'profitable'
            }
        
        monthly_burn = abs(avg_monthly_ebitda)
        runway_months = latest_cash / monthly_burn if monthly_burn > 0 else float('inf')
        
        return {
            'current_cash': latest_cash,
            'avg_monthly_burn': monthly_burn,
            'avg_monthly_ebitda': avg_monthly_ebitda,
            'runway_months': runway_months,
            'status': 'burning' if runway_months < 12 else 'stable'
        }
    
    def get_entity_revenue_comparison(self, month: Optional[str] = None, months: Optional[int] = None, data_type: str = 'actuals') -> Dict:
        """Get revenue comparison between EMEA and ParentCo entities."""
        df = self.data_loader.get_actuals() if data_type == 'actuals' else self.data_loader.get_budget()
        
        if df.empty:
            return {'error': 'No data available'}
        
        # Filter for revenue only
        revenue_df = df[df['account_category'] == 'Revenue'].copy()
        
        if revenue_df.empty:
            return {'error': 'No revenue data found'}
        
        # Convert to USD
        revenue_df_usd = self.data_loader.convert_to_usd(revenue_df)
        
        # Filter by time if specified
        if month:
            month_dt = pd.to_datetime(month)
            revenue_df_usd = revenue_df_usd[revenue_df_usd['month'] == month_dt]
        elif months:
            latest_date = revenue_df_usd['month'].max()
            start_date = latest_date - pd.DateOffset(months=months-1)
            revenue_df_usd = revenue_df_usd[revenue_df_usd['month'] >= start_date]
        
        if revenue_df_usd.empty:
            return {'error': f'No revenue data found for specified time period'}
        
        # Group by entity and month
        entity_revenue = revenue_df_usd.groupby(['entity', 'month'])['amount_usd'].sum().reset_index()
        
        # Separate EMEA and ParentCo data
        emea_data = entity_revenue[entity_revenue['entity'] == 'EMEA']
        parentco_data = entity_revenue[entity_revenue['entity'] == 'ParentCo']
        
        if emea_data.empty or parentco_data.empty:
            return {'error': 'Missing data for one or both entities (EMEA/ParentCo)'}
        
        # Prepare comparison data
        comparison_data = []
        
        # Get all months that have data for both entities
        emea_months = set(emea_data['month'])
        parentco_months = set(parentco_data['month'])
        common_months = emea_months.intersection(parentco_months)
        
        if not common_months:
            return {'error': 'No common months found for both entities'}
        
        for month_dt in sorted(common_months):
            emea_amount = emea_data[emea_data['month'] == month_dt]['amount_usd'].iloc[0]
            parentco_amount = parentco_data[parentco_data['month'] == month_dt]['amount_usd'].iloc[0]
            
            comparison_data.append({
                'month': month_dt,
                'emea_revenue': emea_amount,
                'parentco_revenue': parentco_amount,
                'total_revenue': emea_amount + parentco_amount,
                'emea_percentage': (emea_amount / (emea_amount + parentco_amount) * 100) if (emea_amount + parentco_amount) > 0 else 0
            })
        
        # Calculate totals
        total_emea = sum(item['emea_revenue'] for item in comparison_data)
        total_parentco = sum(item['parentco_revenue'] for item in comparison_data)
        total_combined = total_emea + total_parentco
        
        result = {
            'comparison_data': comparison_data,
            'totals': {
                'emea_total': total_emea,
                'parentco_total': total_parentco,
                'combined_total': total_combined,
                'emea_percentage': (total_emea / total_combined * 100) if total_combined > 0 else 0,
                'parentco_percentage': (total_parentco / total_combined * 100) if total_combined > 0 else 0
            },
            'period_months': len(comparison_data)
        }
        
        # Add time period info
        if month:
            result['single_month'] = month
        elif months:
            result['months_filter'] = months
        
        return result