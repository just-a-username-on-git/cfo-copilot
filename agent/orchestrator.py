"""Agent orchestration module for CFO Copilot."""

import streamlit as st
from typing import Dict, Any, Optional, List
from .data_loader import DataLoader
from .metrics import FinancialMetrics
from .classifier import QuestionClassifier
from .charts import ChartGenerator
from .emojis import *


class CFOAgent:
    """Main agent that orchestrates the CFO Copilot functionality."""
    
    def __init__(self, data_dir: str = "fixtures"):
        self.data_loader = DataLoader(data_dir)
        self.metrics = FinancialMetrics(self.data_loader)
        self.classifier = QuestionClassifier()
        self.chart_generator = ChartGenerator(self.data_loader)
        
        self._initialize_data()
    
    def _initialize_data(self) -> None:
        """Initialize and load all data."""
        try:
            self.data_loader.load_all_data()
            self.data_available = True
        except Exception as e:
            st.error(f"Failed to load data: {str(e)}")
            self.data_available = False
    
    def process_question(self, question: str) -> Dict[str, Any]:
        """Process a user question and return structured response."""
        if not self.data_available:
            return {
                'success': False,
                'error': 'Data not available. Please check CSV files.',
                'response_text': 'I cannot process your question because the financial data is not available.',
                'chart_data': None
            }
        
        classification = self.classifier.classify_question(question)
        
        if classification['confidence'] < 0.3:
            return self._handle_unknown_question(question, classification)
        
        currency = classification.get('filters', {}).get('currency') or 'USD'
        intent = classification['intent']
        
        try:
            if intent == 'revenue_vs_budget':
                return self._handle_revenue_vs_budget(classification, currency)
            elif intent == 'revenue':
                return self._handle_revenue(classification, currency)
            elif intent == 'entity_comparison':
                return self._handle_entity_comparison(classification, currency)
            elif intent == 'gross_margin':
                return self._handle_gross_margin(classification, currency)
            elif intent == 'opex':
                return self._handle_opex(classification, currency)
            elif intent == 'ebitda':
                return self._handle_ebitda(classification, currency)
            elif intent == 'cash_runway':
                return self._handle_cash_runway(classification, currency)
            else:
                return self._handle_unknown_question(question, classification)
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing question: {str(e)}',
                'response_text': 'I encountered an error while processing your question. Please try rephrasing it.',
                'chart_data': None
            }
    
    def _handle_revenue_vs_budget(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle revenue vs budget comparison questions."""
        time_params = classification['time_params']
        
        # Extract specific month if provided
        month = None
        months = None
        
        if time_params['specific_month']:
            # If year not specified, default to the most recent year in the data
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            month = self.classifier.format_month_year(
                time_params['specific_month'],
                latest_year
            )
        elif time_params.get('num_months'):
            # Time duration filtering (e.g., last 6 months)
            months = time_params['num_months']
        
        # Get revenue vs budget data
        data = self.metrics.get_revenue_vs_budget(month, months)
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't find revenue vs budget data. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text
        if month:
            if not time_params['specific_year']:
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'
            else:
                latest_year = time_params['specific_year']
            
            month_str = month
            actual_converted = self.data_loader.convert_usd_to_currency(data['actual'], currency, month_str)
            budget_converted = self.data_loader.convert_usd_to_currency(data['budget'], currency, month_str)
            variance_converted = actual_converted - budget_converted
            
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            escape_char = "\\" if currency == 'USD' else ""
            actual_formatted = f"{escape_char}{currency_symbol}{actual_converted:,.0f}"
            budget_formatted = f"{escape_char}{currency_symbol}{budget_converted:,.0f}"
            variance_formatted = f"{escape_char}{currency_symbol}{variance_converted:,.0f}"
            variance_pct_formatted = f"{data['variance_pct']:+.1f}%"
            
            response_text = (
                f"For {time_params['specific_month']} {latest_year}: "
                f"Actual revenue was {actual_formatted} vs budget of {budget_formatted}. "
                f"This represents a variance of {variance_formatted} ({variance_pct_formatted})."
            )
        else:
            total_actual_converted = 0
            total_budget_converted = 0
            
            for item in data['comparison']:
                month_str = item['month'].strftime('%Y-%m-%d')
                total_actual_converted += self.data_loader.convert_usd_to_currency(item['actual'], currency, month_str)
                total_budget_converted += self.data_loader.convert_usd_to_currency(item['budget'], currency, month_str)
            
            total_variance_pct = ((total_actual_converted - total_budget_converted) / total_budget_converted * 100) if total_budget_converted != 0 else 0
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            escape_char = "\\" if currency == 'USD' else ""
            
            if months:
                period_text = f"over the last {months} months"
            else:
                period_text = "across all available periods"
            
            response_text = (
                f"Revenue comparison {period_text}: "
                f"Total actual revenue was {escape_char}{currency_symbol}{total_actual_converted:,.0f} vs budget of {escape_char}{currency_symbol}{total_budget_converted:,.0f} "
                f"({total_variance_pct:+.1f}% variance)."
            )
        
        return {
            'success': True,
            'intent': 'revenue_vs_budget',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_revenue_vs_budget(x, currency),
            'currency': currency
        }
    
    def _handle_revenue(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle general revenue questions."""
        time_params = classification['time_params']
        
        # Extract specific month if provided
        month = None
        if time_params['specific_month']:
            # If year not specified, default to the most recent year in the data
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            month = self.classifier.format_month_year(
                time_params['specific_month'],
                latest_year
            )
        
        # Get revenue data
        data = self.metrics.get_revenue(month, 'actuals')
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't find revenue data. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text
        if month:
            # Use the corrected year (defaulted to latest year if not specified)
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            # Convert for response text
            month_str = month
            total_converted = self.data_loader.convert_usd_to_currency(data['total'], currency, month_str)
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            # Only escape $ for LaTeX, not EUR symbol
            escape_char = "\\" if currency == 'USD' else ""
            response_text = f"Revenue for {time_params['specific_month']} {latest_year} was {escape_char}{currency_symbol}{total_converted:,.0f}."
        else:
            # For multiple months, convert each month and sum
            total_converted = 0
            for month_dt, amount in data['monthly'].items():
                month_str = month_dt.strftime('%Y-%m-%d')
                total_converted += self.data_loader.convert_usd_to_currency(amount, currency, month_str)
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            # Only escape $ for LaTeX, not EUR symbol
            escape_char = "\\" if currency == 'USD' else ""
            response_text = f"Total revenue across all periods was {escape_char}{currency_symbol}{total_converted:,.0f}."
        
        return {
            'success': True,
            'intent': 'revenue',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self._display_revenue_metric(x, currency),
            'currency': currency
        }
    
    def _handle_gross_margin(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle gross margin questions."""
        time_params = classification['time_params']
        
        # Determine number of months to analyze
        months = time_params.get('num_months', None)
        
        # Get gross margin data
        data = self.metrics.get_gross_margin(months)
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't calculate gross margin. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text
        period_text = f"over the last {months} months" if months else "across all available periods"
        response_text = (
            f"Gross margin {period_text} averaged {data['average_margin_pct']:.1f}%. "
            f"This is calculated as (Revenue - COGS) / Revenue."
        )
        
        return {
            'success': True,
            'intent': 'gross_margin',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_gross_margin_trend(x, currency),
            'currency': currency
        }
    
    def _handle_opex(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle operating expenses questions."""
        time_params = classification['time_params']
        
        # Extract specific month if provided
        month = None
        months = None
        
        if time_params['specific_month']:
            # If year not specified, default to the most recent year in the data
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            month = self.classifier.format_month_year(
                time_params['specific_month'],
                latest_year
            )
        elif time_params.get('num_months'):
            # Time duration filtering (e.g., last 3 months, last quarter)
            months = time_params['num_months']
        
        # Get OpEx data
        data = self.metrics.get_opex_breakdown(month, months)
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't find OpEx data. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text
        if month:
            # Use the corrected year (defaulted to latest year if not specified)
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            # Convert for response text
            month_str = month
            total_converted = self.data_loader.convert_usd_to_currency(data['total'], currency, month_str)
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            # Only escape $ for LaTeX, not EUR symbol
            escape_char = "\\" if currency == 'USD' else ""
            response_text = (
                f"Operating expenses for {time_params['specific_month']} {latest_year} "
                f"totaled {escape_char}{currency_symbol}{total_converted:,.0f}, broken down by category as shown in the chart."
            )
        elif months:
            # Time duration response
            period_text = f"over the last {months} months" if months else "across all available periods"
            response_text = f"Operating expenses {period_text} breakdown by category and time period is shown in the charts below."
        else:
            response_text = "Operating expenses breakdown by category and time period is shown in the charts below."
        
        return {
            'success': True,
            'intent': 'opex',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_opex_breakdown(x, currency),
            'currency': currency
        }
    
    def _handle_ebitda(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle EBITDA questions."""
        time_params = classification['time_params']
        
        # Extract specific month if provided
        month = None
        months = None
        
        if time_params['specific_month']:
            # If year not specified, default to the most recent year in the data
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            month = self.classifier.format_month_year(
                time_params['specific_month'],
                latest_year
            )
        elif time_params.get('num_months'):
            # Time duration filtering (e.g., last 3 months, last quarter)
            months = time_params['num_months']
        
        # Get EBITDA data
        data = self.metrics.get_ebitda(month, months)
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't calculate EBITDA. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text
        if month:
            # Use the corrected year (defaulted to latest year if not specified)
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            # Single month response
            ebitda_value = data['data'][0]['ebitda'] if data['data'] else 0
            month_str = month
            ebitda_converted = self.data_loader.convert_usd_to_currency(ebitda_value, currency, month_str)
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            # Only escape $ for LaTeX, not EUR symbol
            escape_char = "\\" if currency == 'USD' else ""
            response_text = (
                f"EBITDA for {time_params['specific_month']} {latest_year} was {escape_char}{currency_symbol}{ebitda_converted:,.0f}. "
                f"This is calculated as Revenue - COGS - Operating Expenses."
            )
        else:
            # Multi-month response - convert total EBITDA
            period_text = f"over the last {months} months" if months else "across all available periods"
            
            # Convert total EBITDA by summing converted monthly amounts
            total_ebitda_converted = 0
            for item in data['data']:
                month_str = item['month'].strftime('%Y-%m-%d')
                total_ebitda_converted += self.data_loader.convert_usd_to_currency(item['ebitda'], currency, month_str)
            
            avg_ebitda_converted = total_ebitda_converted / data['period_months'] if data['period_months'] > 0 else 0
            currency_symbol = self.data_loader.get_currency_symbol(currency)
            # Only escape $ for LaTeX, not EUR symbol
            escape_char = "\\" if currency == 'USD' else ""
            
            response_text = (
                f"EBITDA {period_text} totaled {escape_char}{currency_symbol}{total_ebitda_converted:,.0f} "
                f"(average {escape_char}{currency_symbol}{avg_ebitda_converted:,.0f} per month). "
                f"This is calculated as Revenue - COGS - Operating Expenses."
            )
        
        return {
            'success': True,
            'intent': 'ebitda',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_ebitda(x, currency),
            'currency': currency
        }
    
    def _handle_cash_runway(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle cash runway questions."""
        # Get cash runway data
        data = self.metrics.get_cash_runway()
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't calculate cash runway. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text with currency conversion
        latest_month = "2024-02-01"  # Use recent month for conversion
        current_cash_converted = self.data_loader.convert_usd_to_currency(data['current_cash'], currency, latest_month)
        currency_symbol = self.data_loader.get_currency_symbol(currency)
        # Only escape $ for LaTeX, not EUR symbol
        escape_char = "\\" if currency == 'USD' else ""
        
        if data['status'] == 'profitable':
            avg_ebitda_converted = self.data_loader.convert_usd_to_currency(data['avg_monthly_ebitda'], currency, latest_month)
            response_text = (
                f"Great news! The company is profitable with positive EBITDA of "
                f"{escape_char}{currency_symbol}{avg_ebitda_converted:,.0f} per month. Current cash position is "
                f"{escape_char}{currency_symbol}{current_cash_converted:,.0f}."
            )
        else:
            avg_burn_converted = self.data_loader.convert_usd_to_currency(data['avg_monthly_burn'], currency, latest_month)
            response_text = (
                f"Current cash runway is {data['runway_months']:.1f} months based on "
                f"{escape_char}{currency_symbol}{current_cash_converted:,.0f} in cash and average monthly burn of "
                f"{escape_char}{currency_symbol}{avg_burn_converted:,.0f} (calculated from last 3 months EBITDA)."
            )
        
        return {
            'success': True,
            'intent': 'cash_runway',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_cash_runway(x, currency),
            'currency': currency
        }
    
    def _handle_unknown_question(self, question: str, classification: Dict) -> Dict[str, Any]:
        """Handle questions that couldn't be classified."""
        sample_questions = self.classifier.get_sample_questions()
        
        response_text = (
            "I'm not sure how to answer that question. Here are some examples of questions I can help with:\n\n"
        )
        
        for sample in sample_questions[:3]:  # Show first 3 examples
            response_text += f"{BULLET} {sample['question']}\n"
        
        return {
            'success': False,
            'error': 'Question not understood',
            'response_text': response_text,
            'chart_data': None,
            'suggestions': [sample['question'] for sample in sample_questions]
        }
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get a summary of available data."""
        if not self.data_available:
            return {'error': 'Data not available'}
        
        date_range = self.data_loader.get_date_range()
        
        summary = {
            'data_available': True,
            'date_range': date_range,
            'entities': ['ParentCo', 'EMEA', 'Consolidated'],
            'currencies': ['USD', 'EUR'],
            'metrics_available': [
                'Revenue vs Budget Comparison',
                'Entity Revenue Comparison (EMEA vs ParentCo)',
                'Gross Margin Analysis & Trends',
                'Operating Expenses Breakdown',
                'EBITDA Calculation & Performance',
                'Cash Runway & Burn Rate Analysis',
                'Multi-period Trend Analysis',
                'Currency Conversion (USD/EUR)'
            ]
        }
        
        return summary
    
    def get_sample_questions(self) -> List[Dict]:
        """Get sample questions for the user interface."""
        return self.classifier.get_sample_questions()
    
    def _display_revenue_metric(self, data: Dict, currency: str) -> None:
        """Display revenue metric with proper currency conversion."""
        if 'monthly' in data and data['monthly']:
            # For multiple months, convert each month and sum
            total_converted = 0
            for month_dt, amount in data['monthly'].items():
                month_str = month_dt.strftime('%Y-%m-%d')
                total_converted += self.data_loader.convert_usd_to_currency(amount, currency, month_str)
        else:
            # For single month, use the latest available month for conversion
            latest_month = "2023-06-01"
            total_converted = self.data_loader.convert_usd_to_currency(data['total'], currency, latest_month)
        
        currency_symbol = self.data_loader.get_currency_symbol(currency)
        self.chart_generator.display_simple_metric(
            f"Revenue ({currency})",
            f"{currency_symbol}{total_converted:,.0f}"
        )
    
    def _handle_entity_comparison(self, classification: Dict, currency: str = 'USD') -> Dict[str, Any]:
        """Handle entity comparison questions (EMEA vs ParentCo)."""
        time_params = classification['time_params']
        filters = classification['filters']
        
        # Check if this is actually an entity comparison
        if filters.get('entity') != 'comparison':
            return {
                'success': False,
                'error': 'Entity comparison requires both EMEA and ParentCo to be mentioned',
                'response_text': 'Please specify both entities for comparison (e.g., "Compare EMEA vs ParentCo revenue")',
                'chart_data': None
            }
        
        # Extract time parameters
        month = None
        months = None
        
        if time_params['specific_month']:
            # If year not specified, default to the most recent year in the data
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            month = self.classifier.format_month_year(
                time_params['specific_month'],
                latest_year
            )
        elif time_params.get('num_months'):
            # Time duration filtering (e.g., last 3 months, last quarter)
            months = time_params['num_months']
        
        # Get entity comparison data
        data = self.metrics.get_entity_revenue_comparison(month, months, 'actuals')
        
        if 'error' in data:
            return {
                'success': False,
                'error': data['error'],
                'response_text': f"I couldn't get entity comparison data. {data['error']}",
                'chart_data': None
            }
        
        # Generate response text with currency conversion
        totals = data['totals']
        
        # Convert totals for response text
        if data['comparison_data']:
            latest_month_str = data['comparison_data'][0]['month'].strftime('%Y-%m-%d')
            emea_total_converted = self.data_loader.convert_usd_to_currency(totals['emea_total'], currency, latest_month_str)
            parentco_total_converted = self.data_loader.convert_usd_to_currency(totals['parentco_total'], currency, latest_month_str)
            combined_total_converted = emea_total_converted + parentco_total_converted
        else:
            emea_total_converted = parentco_total_converted = combined_total_converted = 0
        
        currency_symbol = self.data_loader.get_currency_symbol(currency)
        # Only escape $ for LaTeX, not EUR symbol
        escape_char = "\\" if currency == 'USD' else ""
        
        if month:
            # Single month response
            if not time_params['specific_year']:
                # Get the latest year from the data
                df = self.data_loader.get_consolidated_data('actuals')
                if not df.empty:
                    latest_year = str(df['month'].max().year)
                else:
                    latest_year = '2023'  # Fallback if no data
            else:
                latest_year = time_params['specific_year']
            
            response_text = (
                f"Entity comparison for {time_params['specific_month']} {latest_year}: "
                f"EMEA revenue was {escape_char}{currency_symbol}{emea_total_converted:,.0f} "
                f"({totals['emea_percentage']:.1f}%) vs ParentCo revenue of "
                f"{escape_char}{currency_symbol}{parentco_total_converted:,.0f} "
                f"({totals['parentco_percentage']:.1f}%)."
            )
        else:
            # Multi-month response
            period_text = f"over the last {months} months" if months else "across all available periods"
            response_text = (
                f"Entity comparison {period_text}: "
                f"EMEA total revenue was {escape_char}{currency_symbol}{emea_total_converted:,.0f} "
                f"({totals['emea_percentage']:.1f}%) vs ParentCo total revenue of "
                f"{escape_char}{currency_symbol}{parentco_total_converted:,.0f} "
                f"({totals['parentco_percentage']:.1f}%). "
                f"Combined revenue: {escape_char}{currency_symbol}{combined_total_converted:,.0f}."
            )
        
        return {
            'success': True,
            'intent': 'entity_comparison',
            'response_text': response_text,
            'chart_data': data,
            'chart_function': lambda x: self.chart_generator.display_entity_comparison(x, currency),
            'currency': currency
        }