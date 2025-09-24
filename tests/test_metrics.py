"""
Tests for financial metrics calculations.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from unittest.mock import Mock, patch
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.data_loader import DataLoader
from agent.metrics import FinancialMetrics


class TestFinancialMetrics:
    """Test suite for FinancialMetrics class."""
    
    @pytest.fixture
    def mock_data_loader(self):
        """Create a mock data loader with sample data."""
        loader = Mock(spec=DataLoader)
        
        # Sample consolidated data
        sample_data = pd.DataFrame({
            'month': [
                pd.Timestamp('2023-01-01'),
                pd.Timestamp('2023-01-01'),
                pd.Timestamp('2023-01-01'),
                pd.Timestamp('2023-02-01'),
                pd.Timestamp('2023-02-01'),
                pd.Timestamp('2023-02-01')
            ],
            'account_category': [
                'Revenue', 'COGS', 'Opex:Marketing',
                'Revenue', 'COGS', 'Opex:Marketing'
            ],
            'amount': [100000, 20000, 15000, 110000, 22000, 16000]
        })
        
        # Sample cash data
        cash_data = pd.DataFrame({
            'month': [
                pd.Timestamp('2023-01-01'),
                pd.Timestamp('2023-02-01'),
                pd.Timestamp('2023-03-01')
            ],
            'cash_usd': [1000000, 950000, 900000]
        })
        
        loader.get_consolidated_data.return_value = sample_data
        loader.get_cash.return_value = cash_data
        
        return loader
    
    @pytest.fixture
    def metrics(self, mock_data_loader):
        """Create FinancialMetrics instance with mock data loader."""
        return FinancialMetrics(mock_data_loader)
    
    def test_get_revenue_single_month(self, metrics):
        """Test revenue calculation for a single month."""
        result = metrics.get_revenue('2023-01-01', 'actuals')
        
        assert 'error' not in result
        assert result['total'] == 100000
        assert len(result['monthly']) == 1
    
    def test_get_revenue_all_months(self, metrics):
        """Test revenue calculation for all months."""
        result = metrics.get_revenue(None, 'actuals')
        
        assert 'error' not in result
        assert result['total'] == 210000  # 100000 + 110000
        assert len(result['monthly']) == 2
    
    def test_get_revenue_vs_budget(self, metrics, mock_data_loader):
        """Test revenue vs budget comparison."""
        # Mock budget data
        budget_data = pd.DataFrame({
            'month': [pd.Timestamp('2023-01-01')],
            'account_category': ['Revenue'],
            'amount': [95000]
        })
        
        # Configure mock to return different data for budget
        def side_effect(data_type):
            if data_type == 'budget':
                return budget_data
            else:
                return mock_data_loader.get_consolidated_data.return_value
        
        mock_data_loader.get_consolidated_data.side_effect = side_effect
        
        result = metrics.get_revenue_vs_budget('2023-01-01')
        
        assert 'error' not in result
        assert result['actual'] == 100000
        assert result['budget'] == 95000
        assert result['variance'] == 5000
        assert abs(result['variance_pct'] - 5.26) < 0.1  # Approximately 5.26%
    
    def test_get_gross_margin(self, metrics):
        """Test gross margin calculation."""
        result = metrics.get_gross_margin()
        
        assert 'error' not in result
        assert len(result['data']) == 2  # Two months
        
        # Check first month: (100000 - 20000) / 100000 = 80%
        first_month = result['data'][0]
        assert first_month['revenue'] == 100000
        assert first_month['cogs'] == 20000
        assert first_month['gross_profit'] == 80000
        assert first_month['gross_margin_pct'] == 80.0
    
    def test_get_gross_margin_limited_months(self, metrics):
        """Test gross margin calculation for limited months."""
        result = metrics.get_gross_margin(months=1)
        
        assert 'error' not in result
        assert result['period_months'] == 1
        assert len(result['data']) == 1  # Only latest month
    
    def test_get_opex_breakdown_single_month(self, metrics):
        """Test OpEx breakdown for a single month."""
        result = metrics.get_opex_breakdown('2023-01-01')
        
        assert 'error' not in result
        assert result['total'] == 15000
        assert 'Opex:Marketing' in result['breakdown']
        assert result['breakdown']['Opex:Marketing'] == 15000
    
    def test_get_opex_breakdown_all_months(self, metrics):
        """Test OpEx breakdown for all months."""
        result = metrics.get_opex_breakdown()
        
        assert 'error' not in result
        assert 'monthly_totals' in result
        assert len(result['monthly_totals']) == 2  # Two months
    
    def test_get_ebitda(self, metrics):
        """Test EBITDA calculation."""
        result = metrics.get_ebitda()
        
        assert 'error' not in result
        assert len(result['data']) == 2  # Two months
        
        # Check first month: 100000 - 20000 - 15000 = 65000
        first_month = result['data'][0]
        assert first_month['revenue'] == 100000
        assert first_month['cogs'] == 20000
        assert first_month['opex'] == 15000
        assert first_month['ebitda'] == 65000
        assert first_month['ebitda_margin_pct'] == 65.0
    
    def test_get_cash_runway_profitable(self, metrics):
        """Test cash runway calculation when company is profitable."""
        # Mock EBITDA to return positive values
        with patch.object(metrics, 'get_ebitda') as mock_ebitda:
            mock_ebitda.return_value = {
                'data': [
                    {'ebitda': 50000},
                    {'ebitda': 60000},
                    {'ebitda': 55000}
                ]
            }
            
            result = metrics.get_cash_runway()
            
            assert 'error' not in result
            assert result['status'] == 'profitable'
            assert result['runway_months'] == float('inf')
            assert result['avg_monthly_ebitda'] > 0
    
    def test_get_cash_runway_burning(self, metrics):
        """Test cash runway calculation when company is burning cash."""
        # Mock EBITDA to return negative values (burning cash)
        with patch.object(metrics, 'get_ebitda') as mock_ebitda:
            mock_ebitda.return_value = {
                'data': [
                    {'ebitda': -30000},
                    {'ebitda': -35000},
                    {'ebitda': -32000}
                ]
            }
            
            result = metrics.get_cash_runway()
            
            assert 'error' not in result
            assert result['status'] in ['burning', 'stable']
            assert result['runway_months'] > 0
            assert result['avg_monthly_burn'] > 0
            
            # With 900k cash and ~32k monthly burn, should be ~28 months
            expected_runway = 900000 / 32333  # Approximately
            assert abs(result['runway_months'] - expected_runway) < 1
    
    def test_empty_data_handling(self, mock_data_loader):
        """Test handling of empty data."""
        mock_data_loader.get_consolidated_data.return_value = pd.DataFrame()
        metrics = FinancialMetrics(mock_data_loader)
        
        result = metrics.get_revenue()
        assert 'error' in result
        
        result = metrics.get_gross_margin()
        assert 'error' in result
        
        result = metrics.get_ebitda()
        assert 'error' in result
    
    def test_missing_cash_data(self, mock_data_loader):
        """Test cash runway calculation with missing cash data."""
        mock_data_loader.get_cash.return_value = pd.DataFrame()
        metrics = FinancialMetrics(mock_data_loader)
        
        result = metrics.get_cash_runway()
        assert 'error' in result
    
    def test_revenue_with_no_revenue_category(self, mock_data_loader):
        """Test revenue calculation when no revenue data exists."""
        # Data without revenue category
        no_revenue_data = pd.DataFrame({
            'month': [pd.Timestamp('2023-01-01')],
            'account_category': ['COGS'],
            'amount': [20000]
        })
        
        mock_data_loader.get_consolidated_data.return_value = no_revenue_data
        metrics = FinancialMetrics(mock_data_loader)
        
        result = metrics.get_revenue()
        assert 'error' in result


if __name__ == '__main__':
    pytest.main([__file__])