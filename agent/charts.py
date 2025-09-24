"""
Chart generation utilities for CFO Copilot using Streamlit's built-in charting.
Creates financial visualizations for revenue, margins, expenses, and cash flow.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
from .emojis import *


class ChartGenerator:
    """Generates charts using Streamlit's built-in charting capabilities."""
    
    def __init__(self, data_loader=None):
        self.chart_colors = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e',
            'success': '#2ca02c',
            'warning': '#d62728',
            'info': '#9467bd'
        }
        self.data_loader = data_loader
    
    def display_revenue_vs_budget(self, data: Dict, currency: str = 'USD') -> None:
        """Display revenue vs budget comparison with currency conversion."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        if 'month' in data:  # Single month comparison
            # Convert amounts to display currency
            actual_converted = self._convert_amount_for_display(data['actual'], currency, data['month'])
            budget_converted = self._convert_amount_for_display(data['budget'], currency, data['month'])
            variance_converted = actual_converted - budget_converted
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                # Fix variance display logic: negative variance should show down arrow and red color
                # Streamlit requires a negative numeric value to show down arrow
                if variance_converted < 0:
                    # Negative variance (actual < budget) = underperformance = down arrow + red
                    # Pass negative numeric value to force down arrow
                    delta_value = round(variance_converted)  # This is already negative
                else:
                    # Positive variance (actual > budget) = overperformance = up arrow + green
                    delta_value = round(variance_converted)  # This is positive
                
                st.metric(
                    label=f"Actual Revenue ({currency})",
                    value=f"{currency_symbol}{actual_converted:,.0f}",
                    delta=delta_value
                )
            
            with col2:
                st.metric(
                    label=f"Budget Revenue ({currency})",
                    value=f"{currency_symbol}{budget_converted:,.0f}"
                )
            
            with col3:
                # Fix variance percentage display logic
                # Streamlit determines arrow direction by the sign of the delta value
                if data['variance_pct'] < 0:
                    # Negative variance percentage = underperformance = down arrow
                    delta_value = -abs(round(data['variance_pct'], 1))
                else:
                    # Positive variance percentage = overperformance = up arrow
                    delta_value = round(data['variance_pct'], 1)
                
                st.metric(
                    label="Variance %",
                    value=f"{data['variance_pct']:.1f}%",
                    delta=f"{delta_value:.1f}%"
                )
            
            # Bar chart for comparison - create side-by-side bars with custom colors
            chart_data = pd.DataFrame({
                'Amount': [actual_converted, budget_converted],
                'Type': ['Actual', 'Budget']
            })
            
            # Create Plotly bar chart with custom colors
            fig = px.bar(
                chart_data,
                x='Type',
                y='Amount',
                color='Type',
                color_discrete_map={
                    'Actual': '#2E8B57',  # Sea Green
                    'Budget': '#4682B4'   # Steel Blue
                },
                title=f"Revenue Comparison ({currency})"
            )
            
            # Update layout for better appearance
            fig.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title=f"Amount ({currency_symbol})",
                yaxis_tickformat=f"{currency_symbol},.0f"
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"revenue_vs_budget_{uuid.uuid4().hex}")
            
        else:  # Multiple months comparison
            comparison_data = data['comparison']
            
            # Convert amounts for each month
            converted_data = []
            for item in comparison_data:
                month_str = item['month'].strftime('%Y-%m-%d')
                actual_converted = self._convert_amount_for_display(item['actual'], currency, month_str)
                budget_converted = self._convert_amount_for_display(item['budget'], currency, month_str)
                converted_data.append({
                    'month': item['month'],
                    'actual': actual_converted,
                    'budget': budget_converted
                })
            
            # Prepare data for chart
            chart_df = pd.DataFrame(converted_data)
            chart_df['month'] = pd.to_datetime(chart_df['month'])
            chart_df = chart_df.set_index('month')
            
            # Display chart
            st.line_chart(chart_df[['actual', 'budget']])
            
            # Summary metrics
            total_actual = sum(item['actual'] for item in converted_data)
            total_budget = sum(item['budget'] for item in converted_data)
            total_variance = total_actual - total_budget
            total_variance_pct = (total_variance / total_budget * 100) if total_budget != 0 else 0
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(f"Total Actual ({currency})", f"{currency_symbol}{total_actual:,.0f}")
            with col2:
                st.metric(f"Total Budget ({currency})", f"{currency_symbol}{total_budget:,.0f}")
            with col3:
                # Fix multi-month variance display logic
                # Streamlit determines arrow direction by the sign of the delta value
                if total_variance < 0:
                    # Negative variance = underperformance = down arrow
                    delta_value = -abs(round(total_variance_pct, 1))
                else:
                    # Positive variance = overperformance = up arrow
                    delta_value = round(total_variance_pct, 1)
                
                st.metric(
                    "Total Variance",
                    f"{currency_symbol}{total_variance:,.0f}",
                    f"{delta_value:.1f}%"
                )
    
    def display_gross_margin_trend(self, data: Dict, currency: str = 'USD') -> None:
        """Display gross margin trend over time with currency conversion."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        margin_data = data['data']
        
        if not margin_data:
            st.warning("No gross margin data available")
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        # Convert amounts for display
        converted_data = []
        for item in margin_data:
            month_str = item['month'].strftime('%Y-%m-%d')
            revenue_converted = self._convert_amount_for_display(item['revenue'], currency, month_str)
            cogs_converted = self._convert_amount_for_display(item['cogs'], currency, month_str)
            gross_profit_converted = self._convert_amount_for_display(item['gross_profit'], currency, month_str)
            
            converted_data.append({
                'month': item['month'],
                'revenue': revenue_converted,
                'cogs': cogs_converted,
                'gross_profit': gross_profit_converted,
                'gross_margin_pct': item['gross_margin_pct']  # Percentage stays the same
            })
        
        # Prepare data for chart
        chart_df = pd.DataFrame(converted_data)
        chart_df['month'] = pd.to_datetime(chart_df['month'])
        chart_df = chart_df.set_index('month')
        
        # Display average margin metric
        st.metric(
            label="Average Gross Margin",
            value=f"{data['average_margin_pct']:.1f}%",
            help=f"Average over {data['period_months']} months"
        )
        
        # Line chart for margin trend
        st.line_chart(chart_df[['gross_margin_pct']])
        
        # Additional metrics in columns
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"Revenue vs COGS ({currency})")
            # Create side-by-side bars by restructuring the data
            if len(chart_df) == 1:  # Single month
                # For single month, create side-by-side comparison with custom colors
                revenue_val = chart_df['revenue'].iloc[0]
                cogs_val = chart_df['cogs'].iloc[0]
                revenue_cogs_data = pd.DataFrame({
                    'Amount': [revenue_val, cogs_val],
                    'Type': ['Revenue', 'COGS']
                })
                
                # Create Plotly bar chart with custom colors
                fig = px.bar(
                    revenue_cogs_data,
                    x='Type',
                    y='Amount',
                    color='Type',
                    color_discrete_map={
                        'Revenue': '#2E8B57',  # Sea Green
                        'COGS': '#DC143C'      # Crimson Red
                    }
                )
                
                # Update layout for better appearance
                fig.update_layout(
                    showlegend=False,
                    xaxis_title="",
                    yaxis_title=f"Amount ({currency_symbol})",
                    yaxis_tickformat=f"{currency_symbol},.0f"
                )
                
                st.plotly_chart(fig, use_container_width=True, key=f"revenue_vs_cogs_{uuid.uuid4().hex}")
            else:
                # For multiple months, use line chart to show trends
                revenue_cogs_df = chart_df[['revenue', 'cogs']]
                st.line_chart(revenue_cogs_df)
        
        with col2:
            st.subheader(f"Gross Profit ({currency})")
            st.line_chart(chart_df[['gross_profit']])
    
    def display_opex_breakdown(self, data: Dict, currency: str = 'USD') -> None:
        """Display operating expenses breakdown with currency conversion."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        if 'month' in data:  # Single month breakdown
            breakdown = data['breakdown']
            total = data['total']
            
            # Convert amounts for display
            month_str = data['month']
            total_converted = self._convert_amount_for_display(total, currency, month_str)
            breakdown_converted = {}
            for category, amount in breakdown.items():
                breakdown_converted[category] = self._convert_amount_for_display(amount, currency, month_str)
            
            # Display total metric
            st.metric(f"Total OpEx ({currency})", f"{currency_symbol}{total_converted:,.0f}")
            
            # Prepare data for chart
            categories = list(breakdown_converted.keys())
            amounts = list(breakdown_converted.values())
            
            chart_df = pd.DataFrame({
                'Category': [cat.replace('Opex:', '') for cat in categories],
                'Amount': amounts
            }).set_index('Category')
            
            # Bar chart
            st.bar_chart(chart_df)
            
            # Percentage breakdown
            st.subheader("Percentage Breakdown")
            for category, amount in breakdown_converted.items():
                percentage = (amount / total_converted * 100) if total_converted > 0 else 0
                st.write(f"**{category.replace('Opex:', '')}**: {currency_symbol}{amount:,.0f} ({percentage:.1f}%)")
        
        else:  # Multiple months
            monthly_totals = data['monthly_totals']
            
            # Convert monthly totals
            converted_totals = {}
            for month_dt, total in monthly_totals.items():
                month_str = month_dt.strftime('%Y-%m-%d')
                converted_totals[month_dt] = self._convert_amount_for_display(total, currency, month_str)
            
            # Total OpEx trend
            totals_df = pd.DataFrame(list(converted_totals.items()), columns=['month', 'total'])
            totals_df['month'] = pd.to_datetime(totals_df['month'])
            totals_df = totals_df.set_index('month')
            
            st.subheader(f"Total OpEx Trend ({currency})")
            st.line_chart(totals_df)
            
            # Category breakdown over time
            monthly_breakdown = data['monthly_breakdown']
            if monthly_breakdown:
                # Convert breakdown amounts
                converted_breakdown = {}
                for month_dt, categories in monthly_breakdown.items():
                    month_str = month_dt.strftime('%Y-%m-%d')
                    converted_breakdown[month_dt] = {}
                    for category, amount in categories.items():
                        converted_breakdown[month_dt][category] = self._convert_amount_for_display(amount, currency, month_str)
                
                breakdown_df = pd.DataFrame(converted_breakdown)
                breakdown_df.index = pd.to_datetime(breakdown_df.index)
                
                st.subheader(f"OpEx by Category Over Time ({currency})")
                st.line_chart(breakdown_df)
    
    def display_ebitda(self, data: Dict, currency: str = 'USD') -> None:
        """Display EBITDA calculation and trend with currency conversion."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        ebitda_data = data['data']
        
        if not ebitda_data:
            st.warning("No EBITDA data available")
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        # Convert amounts for display
        converted_data = []
        total_ebitda_converted = 0
        
        for item in ebitda_data:
            month_str = item['month'].strftime('%Y-%m-%d')
            revenue_converted = self._convert_amount_for_display(item['revenue'], currency, month_str)
            cogs_converted = self._convert_amount_for_display(item['cogs'], currency, month_str)
            opex_converted = self._convert_amount_for_display(item['opex'], currency, month_str)
            ebitda_converted = self._convert_amount_for_display(item['ebitda'], currency, month_str)
            
            converted_data.append({
                'month': item['month'],
                'revenue': revenue_converted,
                'cogs': cogs_converted,
                'opex': opex_converted,
                'ebitda': ebitda_converted,
                'ebitda_margin_pct': item['ebitda_margin_pct']  # Percentage stays the same
            })
            
            total_ebitda_converted += ebitda_converted
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                f"Total EBITDA ({currency})",
                f"{currency_symbol}{total_ebitda_converted:,.0f}",
                help=f"Over {data['period_months']} months"
            )
        
        with col2:
            avg_ebitda = total_ebitda_converted / data['period_months'] if data['period_months'] > 0 else 0
            st.metric(f"Average Monthly EBITDA ({currency})", f"{currency_symbol}{avg_ebitda:,.0f}")
        
        with col3:
            latest_margin = ebitda_data[-1]['ebitda_margin_pct'] if ebitda_data else 0
            st.metric("Latest EBITDA Margin", f"{latest_margin:.1f}%")
        
        # Prepare data for charts
        chart_df = pd.DataFrame(converted_data)
        chart_df['month'] = pd.to_datetime(chart_df['month'])
        chart_df = chart_df.set_index('month')
        
        # EBITDA trend - only show for multiple months (check single_month flag from data)
        if 'single_month' not in data:
            st.subheader("EBITDA Trend")
            st.line_chart(chart_df[['ebitda']])
        else:
            # For single month, show individual EBITDA components as metrics
            single_month_data = chart_df.iloc[0]
            st.subheader(f"EBITDA Breakdown ({currency})")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Revenue", f"{currency_symbol}{single_month_data['revenue']:,.0f}")
            with col2:
                st.metric("COGS", f"{currency_symbol}{single_month_data['cogs']:,.0f}")
            with col3:
                st.metric("OpEx", f"{currency_symbol}{single_month_data['opex']:,.0f}")
            with col4:
                st.metric("EBITDA", f"{currency_symbol}{single_month_data['ebitda']:,.0f}")
        
        # Revenue components
        st.subheader(f"Revenue Components ({currency})")
        
        # For multiple months, create a grouped bar chart using Plotly
        if 'single_month' not in data:
            # Reshape data for grouped bars
            components_data = []
            for month, row in chart_df.iterrows():
                # Use readable month format (e.g., "Oct 2023")
                month_label = month.strftime('%b %Y')
                components_data.extend([
                    {'Month': month_label, 'Component': 'Revenue', 'Amount': row['revenue']},
                    {'Month': month_label, 'Component': 'COGS', 'Amount': row['cogs']},
                    {'Month': month_label, 'Component': 'OpEx', 'Amount': row['opex']}
                ])
            
            components_df_plotly = pd.DataFrame(components_data)
            
            # Create grouped bar chart
            fig = px.bar(
                components_df_plotly,
                x='Month',
                y='Amount',
                color='Component',
                color_discrete_map={
                    'Revenue': '#2E8B57',  # Sea Green
                    'COGS': '#DC143C',     # Crimson Red
                    'OpEx': '#FF8C00'      # Dark Orange
                },
                barmode='group'
            )
            
            # Update layout
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title=f"Amount ({currency_symbol})",
                yaxis_tickformat=f"{currency_symbol},.0f",
                legend_title="Component"
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"ebitda_components_multi_{uuid.uuid4().hex}")
        else:
            # For single month, create simple side-by-side comparison
            single_month_data = chart_df.iloc[0]
            components_data = pd.DataFrame({
                'Amount': [single_month_data['revenue'], single_month_data['cogs'], single_month_data['opex']],
                'Component': ['Revenue', 'COGS', 'OpEx']
            })
            
            # Create bar chart with custom colors
            fig = px.bar(
                components_data,
                x='Component',
                y='Amount',
                color='Component',
                color_discrete_map={
                    'Revenue': '#2E8B57',  # Sea Green
                    'COGS': '#DC143C',     # Crimson Red
                    'OpEx': '#FF8C00'      # Dark Orange
                }
            )
            
            # Update layout
            fig.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title=f"Amount ({currency_symbol})",
                yaxis_tickformat=f"{currency_symbol},.0f"
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"ebitda_components_single_{uuid.uuid4().hex}")
        
        # EBITDA margin trend - only show for multiple months
        if 'single_month' not in data:
            st.subheader("EBITDA Margin %")
            st.line_chart(chart_df[['ebitda_margin_pct']])
        # For single month, margin is already shown in the top metrics, no need to repeat
    
    def display_cash_runway(self, data: Dict, currency: str = 'USD') -> None:
        """Display cash runway analysis with currency conversion."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        # Convert cash amounts for display (use latest month for conversion)
        # Cash is always in USD, so we need to convert for display
        latest_month = "2024-02-01"  # Use a recent month for conversion
        current_cash_converted = self._convert_amount_for_display(data['current_cash'], currency, latest_month)
        
        # Main metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                f"Current Cash ({currency})",
                f"{currency_symbol}{current_cash_converted:,.0f}"
            )
        
        with col2:
            if data['status'] == 'profitable':
                avg_ebitda_converted = self._convert_amount_for_display(data['avg_monthly_ebitda'], currency, latest_month)
                st.metric(
                    f"Monthly EBITDA ({currency})",
                    f"{currency_symbol}{avg_ebitda_converted:,.0f}",
                    delta=f"Profitable {CHECK_MARK}"
                )
            else:
                avg_burn_converted = self._convert_amount_for_display(data['avg_monthly_burn'], currency, latest_month)
                st.metric(
                    f"Monthly Burn ({currency})",
                    f"{currency_symbol}{avg_burn_converted:,.0f}"
                )
        
        with col3:
            if data['runway_months'] == float('inf'):
                runway_display = f"{INFINITY} (Profitable)"
                delta_color = "normal"
            else:
                runway_display = f"{data['runway_months']:.1f} months"
                delta_color = "inverse" if data['runway_months'] < 12 else "normal"
            
            st.metric(
                "Cash Runway",
                runway_display,
                delta=data['status'].title()
            )
        
        # Status indicator
        if data['status'] == 'profitable':
            st.success(f"{PARTY} Company is profitable with positive EBITDA!")
        elif data['runway_months'] < 6:
            st.error(f"{WARNING} Critical: Less than 6 months runway remaining")
        elif data['runway_months'] < 12:
            st.warning(f"{WARNING} Warning: Less than 12 months runway remaining")
        else:
            st.info(f"{CHECK_MARK} Healthy cash position")
    
    def display_simple_metric(self, label: str, value: Any, delta: Optional[Any] = None) -> None:
        """Display a simple metric card."""
        st.metric(label=label, value=value, delta=delta)
    
    def display_data_table(self, data: pd.DataFrame, title: str = "Data Table") -> None:
        """Display a formatted data table."""
        st.subheader(title)
        
        # Format numeric columns
        formatted_data = data.copy()
        for col in formatted_data.columns:
            if formatted_data[col].dtype in ['float64', 'int64']:
                if 'pct' in col.lower() or 'percent' in col.lower():
                    formatted_data[col] = formatted_data[col].apply(lambda x: f"{x:.1f}%")
                else:
                    formatted_data[col] = formatted_data[col].apply(lambda x: f"${x:,.0f}" if x >= 0 else f"-${abs(x):,.0f}")
        
        st.dataframe(formatted_data, use_container_width=True)
    
    def display_error_message(self, message: str) -> None:
        """Display an error message."""
        st.error(f"{CROSS_MARK} {message}")
    
    def display_info_message(self, message: str) -> None:
        """Display an info message."""
        st.info(f"{INFO} {message}")
    
    def display_success_message(self, message: str) -> None:
        """Display a success message."""
        st.success(f"{CHECK_MARK} {message}")
    
    def _get_currency_symbol(self, currency: str) -> str:
        """Get currency symbol for display."""
        symbols = {
            'USD': '$',
            'EUR': EURO
        }
        return symbols.get(currency, currency)
    
    def _convert_amount_for_display(self, amount_usd: float, target_currency: str, month: str) -> float:
        """Convert USD amount to target currency for display."""
        if self.data_loader is None:
            return amount_usd  # Fallback to USD if no data loader
        
        return self.data_loader.convert_usd_to_currency(amount_usd, target_currency, month)
    
    def display_entity_comparison(self, data: Dict, currency: str = 'USD') -> None:
        """Display entity comparison between EMEA and ParentCo."""
        if 'error' in data:
            st.error(data['error'])
            return
        
        comparison_data = data['comparison_data']
        totals = data['totals']
        
        if not comparison_data:
            st.warning("No comparison data available")
            return
        
        # Get currency symbol
        currency_symbol = self._get_currency_symbol(currency)
        
        # Convert amounts for display
        converted_comparison = []
        for item in comparison_data:
            month_str = item['month'].strftime('%Y-%m-%d')
            emea_converted = self._convert_amount_for_display(item['emea_revenue'], currency, month_str)
            parentco_converted = self._convert_amount_for_display(item['parentco_revenue'], currency, month_str)
            
            converted_comparison.append({
                'month': item['month'],
                'emea_revenue': emea_converted,
                'parentco_revenue': parentco_converted,
                'total_revenue': emea_converted + parentco_converted,
                'emea_percentage': item['emea_percentage']
            })
        
        # Convert totals
        if converted_comparison:
            latest_month = converted_comparison[0]['month'].strftime('%Y-%m-%d')
            emea_total_converted = self._convert_amount_for_display(totals['emea_total'], currency, latest_month)
            parentco_total_converted = self._convert_amount_for_display(totals['parentco_total'], currency, latest_month)
            combined_total_converted = emea_total_converted + parentco_total_converted
        else:
            emea_total_converted = parentco_total_converted = combined_total_converted = 0
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                f"EMEA Total ({currency})",
                f"{currency_symbol}{emea_total_converted:,.0f}",
                delta=f"{totals['emea_percentage']:.1f}% of total"
            )
        
        with col2:
            st.metric(
                f"ParentCo Total ({currency})",
                f"{currency_symbol}{parentco_total_converted:,.0f}",
                delta=f"{totals['parentco_percentage']:.1f}% of total"
            )
        
        with col3:
            st.metric(
                f"Combined Total ({currency})",
                f"{currency_symbol}{combined_total_converted:,.0f}",
                help=f"Over {data['period_months']} months"
            )
        
        # Entity comparison chart
        if len(converted_comparison) == 1:
            # Single month - side-by-side bar chart
            st.subheader(f"Revenue Comparison ({currency})")
            single_month_data = converted_comparison[0]
            
            comparison_chart_data = pd.DataFrame({
                'Amount': [single_month_data['emea_revenue'], single_month_data['parentco_revenue']],
                'Entity': ['EMEA', 'ParentCo']
            })
            
            # Create Plotly bar chart with custom colors
            fig = px.bar(
                comparison_chart_data,
                x='Entity',
                y='Amount',
                color='Entity',
                color_discrete_map={
                    'EMEA': '#2E8B57',      # Sea Green
                    'ParentCo': '#4682B4'   # Steel Blue
                }
            )
            
            # Update layout
            fig.update_layout(
                showlegend=False,
                xaxis_title="Entity",
                yaxis_title=f"Revenue ({currency_symbol})",
                yaxis_tickformat=f"{currency_symbol},.0f"
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"entity_comparison_single_{uuid.uuid4().hex}")
            
        else:
            # Multiple months - line chart showing trends
            st.subheader(f"Revenue Trends by Entity ({currency})")
            
            # Prepare data for line chart
            chart_df = pd.DataFrame(converted_comparison)
            chart_df['month'] = pd.to_datetime(chart_df['month'])
            chart_df = chart_df.set_index('month')
            
            # Create line chart using Plotly for better control
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=chart_df.index,
                y=chart_df['emea_revenue'],
                mode='lines+markers',
                name='EMEA',
                line=dict(color='#2E8B57', width=3),
                marker=dict(size=8)
            ))
            
            fig.add_trace(go.Scatter(
                x=chart_df.index,
                y=chart_df['parentco_revenue'],
                mode='lines+markers',
                name='ParentCo',
                line=dict(color='#4682B4', width=3),
                marker=dict(size=8)
            ))
            
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title=f"Revenue ({currency_symbol})",
                yaxis_tickformat=f"{currency_symbol},.0f",
                legend=dict(
                    yanchor="top",
                    y=0.99,
                    xanchor="left",
                    x=0.01
                )
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"entity_comparison_multi_{uuid.uuid4().hex}")
        
        # Market share analysis
        st.subheader("Market Share Analysis")
        
        if len(converted_comparison) == 1:
            # Single month - pie chart
            single_month_data = converted_comparison[0]
            
            pie_data = pd.DataFrame({
                'Entity': ['EMEA', 'ParentCo'],
                'Revenue': [single_month_data['emea_revenue'], single_month_data['parentco_revenue']]
            })
            
            fig = px.pie(
                pie_data,
                values='Revenue',
                names='Entity',
                color_discrete_map={
                    'EMEA': '#2E8B57',
                    'ParentCo': '#4682B4'
                }
            )
            
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(showlegend=True)
            
            st.plotly_chart(fig, use_container_width=True, key=f"entity_pie_{uuid.uuid4().hex}")
            
        else:
            # Multiple months - percentage-based stacked area chart
            chart_df = pd.DataFrame(converted_comparison)
            chart_df['month'] = pd.to_datetime(chart_df['month'])
            chart_df = chart_df.set_index('month')
            
            # Calculate percentages for each month
            chart_df['emea_percentage'] = (chart_df['emea_revenue'] / chart_df['total_revenue']) * 100
            chart_df['parentco_percentage'] = (chart_df['parentco_revenue'] / chart_df['total_revenue']) * 100
            
            fig = go.Figure()
            
            # Add ParentCo first (bottom layer)
            fig.add_trace(go.Scatter(
                x=chart_df.index,
                y=chart_df['parentco_percentage'],
                mode='lines',
                name='ParentCo',
                fill='tozeroy',
                fillcolor='rgba(70, 130, 180, 0.6)',
                line=dict(color='#4682B4', width=0),
                hovertemplate='<b>ParentCo</b><br>%{y:.1f}%<extra></extra>'
            ))
            
            # Add EMEA on top (stacked to 100%)
            fig.add_trace(go.Scatter(
                x=chart_df.index,
                y=chart_df['emea_percentage'] + chart_df['parentco_percentage'],
                mode='lines',
                name='EMEA',
                fill='tonexty',
                fillcolor='rgba(46, 139, 87, 0.6)',
                line=dict(color='#2E8B57', width=0),
                hovertemplate='<b>EMEA</b><br>%{customdata:.1f}%<extra></extra>',
                customdata=chart_df['emea_percentage']
            ))
            
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Market Share (%)",
                yaxis_tickformat=".0f",
                yaxis_range=[0, 100],
                hovermode='x unified',
                legend=dict(
                    yanchor="top",
                    y=0.99,
                    xanchor="left",
                    x=0.01
                )
            )
            
            st.plotly_chart(fig, use_container_width=True, key=f"entity_market_share_{uuid.uuid4().hex}")