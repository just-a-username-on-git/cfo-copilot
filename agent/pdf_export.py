"""PDF export functionality for CFO Copilot."""

import io
import base64
from typing import Dict, List, Optional
import pandas as pd
from datetime import datetime
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from .emojis import *


class PDFExporter:
    """Generates PDF reports from financial data with visual charts."""
    
    def __init__(self, cfo_agent):
        self.cfo_agent = cfo_agent
        pio.kaleido.scope.default_format = "png"
        pio.kaleido.scope.default_width = 800
        pio.kaleido.scope.default_height = 400
    
    def generate_executive_summary(self, currency: str = 'USD') -> Dict:
        """Generate comprehensive executive summary data for PDF export."""
        try:
            # Get key metrics for last 6 months for better trend analysis
            revenue_data = self.cfo_agent.metrics.get_revenue_vs_budget(months=6)
            margin_data = self.cfo_agent.metrics.get_gross_margin(months=6)
            opex_data = self.cfo_agent.metrics.get_opex_breakdown(months=6)
            ebitda_data = self.cfo_agent.metrics.get_ebitda(months=6)
            cash_data = self.cfo_agent.metrics.get_cash_runway()
            
            # Get entity comparison data
            entity_data = self.cfo_agent.metrics.get_entity_revenue_comparison(months=6)
            
            # Generate chart images
            charts = self._generate_chart_images(
                revenue_data, margin_data, ebitda_data, entity_data, currency
            )
            
            # Compile comprehensive summary
            summary = {
                'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'currency': currency,
                'revenue': revenue_data,
                'gross_margin': margin_data,
                'opex': opex_data,
                'ebitda': ebitda_data,
                'cash_runway': cash_data,
                'entity_comparison': entity_data,
                'charts': charts
            }
            
            return summary
            
        except Exception as e:
            return {'error': f'Failed to generate summary: {str(e)}'}
    
    def _generate_chart_images(self, revenue_data: Dict, margin_data: Dict,
                              ebitda_data: Dict, entity_data: Dict, currency: str) -> Dict:
        """Generate base64-encoded chart images for PDF inclusion."""
        charts = {}
        currency_symbol = '$' if currency == 'USD' else EURO
        
        try:
            # 1. Revenue vs Budget Chart
            if 'comparison' in revenue_data and revenue_data['comparison']:
                charts['revenue_trend'] = self._create_revenue_chart(revenue_data, currency_symbol)
            
            # 2. EBITDA Trend Chart
            if 'data' in ebitda_data and ebitda_data['data']:
                charts['ebitda_trend'] = self._create_ebitda_chart(ebitda_data, currency_symbol)
            
            # 3. Gross Margin Trend Chart
            if 'data' in margin_data and margin_data['data']:
                charts['margin_trend'] = self._create_margin_chart(margin_data)
            
            # 4. Entity Comparison Chart
            if 'comparison_data' in entity_data and entity_data['comparison_data']:
                charts['entity_comparison'] = self._create_entity_chart(entity_data, currency_symbol)
            
            # 5. Cash Flow Overview Chart
            charts['cash_overview'] = self._create_cash_overview_chart()
            
        except Exception as e:
            st.warning(f"Some charts could not be generated: {str(e)}")
        
        return charts
    
    def _create_revenue_chart(self, revenue_data: Dict, currency_symbol: str) -> str:
        """Create revenue vs budget trend chart."""
        comparison_data = revenue_data['comparison']
        
        months = [item['month'].strftime('%b %Y') for item in comparison_data]
        actual = [item['actual'] for item in comparison_data]
        budget = [item['budget'] for item in comparison_data]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=months, y=actual, mode='lines+markers',
            name='Actual', line=dict(color='#2E8B57', width=3),
            marker=dict(size=8)
        ))
        
        fig.add_trace(go.Scatter(
            x=months, y=budget, mode='lines+markers',
            name='Budget', line=dict(color='#4682B4', width=3),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title='Revenue vs Budget Trend',
            xaxis_title='Month',
            yaxis_title=f'Revenue ({currency_symbol})',
            yaxis_tickformat=f'{currency_symbol},.0f',
            template='plotly_white',
            height=400
        )
        
        img_bytes = pio.to_image(fig, format="png")
        img_base64 = base64.b64encode(img_bytes).decode()
        return f"data:image/png;base64,{img_base64}"
    
    def _create_ebitda_chart(self, ebitda_data: Dict, currency_symbol: str) -> str:
        """Create EBITDA trend chart."""
        data = ebitda_data['data']
        
        # Prepare data
        months = [item['month'].strftime('%b %Y') for item in data]
        ebitda = [item['ebitda'] for item in data]
        margin_pct = [item['ebitda_margin_pct'] for item in data]
        
        # Create dual-axis chart
        fig = go.Figure()
        
        # EBITDA bars
        fig.add_trace(go.Bar(
            x=months, y=ebitda, name='EBITDA',
            marker_color='#2E8B57', yaxis='y'
        ))
        
        # Margin line
        fig.add_trace(go.Scatter(
            x=months, y=margin_pct, mode='lines+markers',
            name='EBITDA Margin %', line=dict(color='#FF8C00', width=3),
            marker=dict(size=8), yaxis='y2'
        ))
        
        fig.update_layout(
            title='EBITDA Performance & Margin Trend',
            xaxis_title='Month',
            yaxis=dict(title=f'EBITDA ({currency_symbol})', side='left'),
            yaxis2=dict(title='Margin (%)', side='right', overlaying='y'),
            template='plotly_white',
            height=400
        )
        
        # Convert to base64
        img_bytes = pio.to_image(fig, format="png")
        img_base64 = base64.b64encode(img_bytes).decode()
        return f"data:image/png;base64,{img_base64}"
    
    def _create_margin_chart(self, margin_data: Dict) -> str:
        """Create gross margin trend chart."""
        data = margin_data['data']
        
        # Prepare data
        months = [item['month'].strftime('%b %Y') for item in data]
        margin_pct = [item['gross_margin_pct'] for item in data]
        
        # Create chart
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=months, y=margin_pct, mode='lines+markers',
            name='Gross Margin %', line=dict(color='#9467bd', width=3),
            marker=dict(size=8), fill='tonexty'
        ))
        
        fig.update_layout(
            title='Gross Margin Trend',
            xaxis_title='Month',
            yaxis_title='Gross Margin (%)',
            template='plotly_white',
            height=400
        )
        
        # Convert to base64
        img_bytes = pio.to_image(fig, format="png")
        img_base64 = base64.b64encode(img_bytes).decode()
        return f"data:image/png;base64,{img_base64}"
    
    def _create_entity_chart(self, entity_data: Dict, currency_symbol: str) -> str:
        """Create entity comparison chart."""
        comparison_data = entity_data['comparison_data']
        
        # Prepare data
        months = [item['month'].strftime('%b %Y') for item in comparison_data]
        emea_revenue = [item['emea_revenue'] for item in comparison_data]
        parentco_revenue = [item['parentco_revenue'] for item in comparison_data]
        
        # Create stacked bar chart
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=months, y=emea_revenue, name='EMEA',
            marker_color='#2E8B57'
        ))
        
        fig.add_trace(go.Bar(
            x=months, y=parentco_revenue, name='ParentCo',
            marker_color='#4682B4'
        ))
        
        fig.update_layout(
            title='Revenue by Entity',
            xaxis_title='Month',
            yaxis_title=f'Revenue ({currency_symbol})',
            yaxis_tickformat=f'{currency_symbol},.0f',
            barmode='stack',
            template='plotly_white',
            height=400
        )
        
        # Convert to base64
        img_bytes = pio.to_image(fig, format="png")
        img_base64 = base64.b64encode(img_bytes).decode()
        return f"data:image/png;base64,{img_base64}"
    
    def _create_cash_overview_chart(self) -> str:
        """Create cash position overview chart."""
        try:
            # Get cash data from data loader
            cash_df = self.cfo_agent.data_loader.load_cash_data()
            
            # Prepare data for last 12 months
            cash_df['month'] = pd.to_datetime(cash_df['month'])
            cash_df = cash_df.sort_values('month').tail(12)
            
            months = cash_df['month'].dt.strftime('%b %Y').tolist()
            cash_amounts = cash_df['cash_usd'].tolist()
            
            # Create chart
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=months, y=cash_amounts, mode='lines+markers',
                name='Cash Position', line=dict(color='#1f77b4', width=3),
                marker=dict(size=8), fill='tonexty'
            ))
            
            fig.update_layout(
                title='Cash Position Trend',
                xaxis_title='Month',
                yaxis_title='Cash (USD)',
                yaxis_tickformat='$,.0f',
                template='plotly_white',
                height=400
            )
            
            # Convert to base64
            img_bytes = pio.to_image(fig, format="png")
            img_base64 = base64.b64encode(img_bytes).decode()
            return f"data:image/png;base64,{img_base64}"
            
        except Exception as e:
            # Return placeholder if cash chart fails
            return ""
    
    def generate_pdf_report(self, currency: str = 'USD') -> bytes:
        """Generate actual PDF report using reportlab."""
        try:
            # Generate summary data
            summary = self.generate_executive_summary(currency)
            
            if 'error' in summary:
                return self._create_error_pdf(summary['error'])
            
            # Create PDF using reportlab
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                                  topMargin=72, bottomMargin=18)
            
            # Build PDF content
            story = []
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#2E8B57')
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=12,
                spaceBefore=20,
                textColor=colors.HexColor('#2E8B57')
            )
            
            # Title
            story.append(Paragraph("CFO Executive Summary", title_style))
            story.append(Paragraph(f"Financial Performance Report", styles['Normal']))
            story.append(Paragraph(f"Generated on {summary['generated_at']} | Currency: {currency}", styles['Normal']))
            story.append(Spacer(1, 20))
            
            # Executive Overview
            story.append(Paragraph("Executive Overview", heading_style))
            story.append(Paragraph(
                f"This comprehensive financial report provides key performance indicators, trends, and insights "
                f"for strategic decision-making. All metrics are presented in {currency} for consistency.",
                styles['Normal']
            ))
            story.append(Spacer(1, 20))
            
            # Add sections with data
            currency_symbol = '$' if currency == 'USD' else EURO
            
            # Revenue Performance
            if 'revenue' in summary and 'error' not in summary['revenue']:
                story.extend(self._add_revenue_section_pdf(summary['revenue'], currency_symbol, styles))
                story.append(PageBreak())
            
            # EBITDA Performance
            if 'ebitda' in summary and 'error' not in summary['ebitda']:
                story.extend(self._add_ebitda_section_pdf(summary['ebitda'], currency_symbol, styles))
            
            # Cash Position
            if 'cash_runway' in summary and 'error' not in summary['cash_runway']:
                story.extend(self._add_cash_section_pdf(summary['cash_runway'], currency_symbol, styles))
            
            # Entity Performance
            if 'entity_comparison' in summary and 'error' not in summary['entity_comparison']:
                story.extend(self._add_entity_section_pdf(summary['entity_comparison'], currency_symbol, styles))
            
            # Add charts if available (remove separate charts section to avoid empty page)
            charts = summary.get('charts', {})
            if charts:
                story.extend(self._add_charts_inline_pdf(charts, styles))
            
            # Build PDF
            doc.build(story)
            
            # Get PDF bytes
            pdf_bytes = buffer.getvalue()
            buffer.close()
            
            return pdf_bytes
            
        except Exception as e:
            return self._create_error_pdf(f"Failed to generate PDF: {str(e)}")
    
    def _create_error_pdf(self, error_message: str) -> bytes:
        """Create a simple error PDF."""
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4)
            styles = getSampleStyleSheet()
            
            story = [
                Paragraph("PDF Generation Error", styles['Title']),
                Spacer(1, 20),
                Paragraph(f"Error: {error_message}", styles['Normal']),
                Spacer(1, 10),
                Paragraph("Please try again or contact support if the issue persists.", styles['Normal'])
            ]
            
            doc.build(story)
            pdf_bytes = buffer.getvalue()
            buffer.close()
            return pdf_bytes
            
        except:
            return b""
    
    def _add_revenue_section_pdf(self, revenue_data: Dict, currency_symbol: str, styles) -> List:
        """Add revenue section to PDF."""
        elements = []
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#2E8B57')
        )
        
        elements.append(Paragraph("Revenue Performance", heading_style))
        
        if 'comparison' in revenue_data:
            # Summary metrics
            total_actual = sum(item['actual'] for item in revenue_data['comparison'])
            total_budget = sum(item['budget'] for item in revenue_data['comparison'])
            total_variance = total_actual - total_budget
            variance_pct = (total_variance / total_budget * 100) if total_budget != 0 else 0
            
            elements.append(Paragraph(f"Total Actual Revenue: {currency_symbol}{total_actual:,.0f}", styles['Normal']))
            elements.append(Paragraph(f"Total Budget: {currency_symbol}{total_budget:,.0f}", styles['Normal']))
            elements.append(Paragraph(f"Variance: {currency_symbol}{total_variance:,.0f} ({variance_pct:+.1f}%)", styles['Normal']))
            elements.append(Spacer(1, 10))
            
            # Monthly breakdown table
            table_data = [['Month', 'Actual', 'Budget', 'Variance', 'Variance %']]
            for item in revenue_data['comparison']:
                table_data.append([
                    item['month'].strftime('%b %Y'),
                    f"{currency_symbol}{item['actual']:,.0f}",
                    f"{currency_symbol}{item['budget']:,.0f}",
                    f"{currency_symbol}{item['variance']:,.0f}",
                    f"{item['variance_pct']:+.1f}%"
                ])
            
            table = Table(table_data, colWidths=[1.5*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E8B57')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 15))
            
            # Add Revenue vs Budget chart if available
            try:
                revenue_data_for_chart = {'comparison': revenue_data['comparison']}
                charts = self._generate_chart_images(revenue_data_for_chart, {}, {}, {}, 'USD')
                if 'revenue_trend' in charts and charts['revenue_trend']:
                    # Decode base64 image
                    image_data = base64.b64decode(charts['revenue_trend'].split(',')[1])
                    image_buffer = io.BytesIO(image_data)
                    
                    # Add chart to PDF
                    img = Image(image_buffer, width=5*inch, height=2.5*inch)
                    chart_title_style = ParagraphStyle(
                        'ChartTitle',
                        parent=styles['Normal'],
                        fontSize=12,
                        spaceAfter=8,
                        spaceBefore=10,
                        textColor=colors.HexColor('#2E8B57'),
                        fontName='Helvetica-Bold'
                    )
                    elements.append(Paragraph("Revenue vs Budget Trend", chart_title_style))
                    elements.append(img)
                    elements.append(Spacer(1, 15))
            except Exception as e:
                # Skip chart if it can't be rendered
                pass
        
        return elements
    
    def _add_ebitda_section_pdf(self, ebitda_data: Dict, currency_symbol: str, styles) -> List:
        """Add EBITDA section to PDF."""
        elements = []
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#2E8B57')
        )
        
        chart_title_style = ParagraphStyle(
            'ChartTitle',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=8,
            spaceBefore=10,
            textColor=colors.HexColor('#2E8B57'),
            fontName='Helvetica-Bold'
        )
        
        elements.append(Paragraph("EBITDA Performance", heading_style))
        
        total_ebitda = ebitda_data.get('total_ebitda', 0)
        period_months = ebitda_data.get('period_months', 1)
        avg_monthly = total_ebitda / period_months if period_months > 0 else 0
        
        elements.append(Paragraph(f"Total EBITDA: {currency_symbol}{total_ebitda:,.0f}", styles['Normal']))
        elements.append(Paragraph(f"Average Monthly EBITDA: {currency_symbol}{avg_monthly:,.0f}", styles['Normal']))
        elements.append(Paragraph(f"Period: {period_months} months", styles['Normal']))
        elements.append(Spacer(1, 15))
        
        # Add EBITDA chart if available
        try:
            charts = self._generate_chart_images({}, {}, ebitda_data, {}, 'USD')
            if 'ebitda_trend' in charts and charts['ebitda_trend']:
                # Decode base64 image
                image_data = base64.b64decode(charts['ebitda_trend'].split(',')[1])
                image_buffer = io.BytesIO(image_data)
                
                # Add chart to PDF
                img = Image(image_buffer, width=5*inch, height=2.5*inch)
                elements.append(Paragraph("EBITDA Performance & Margin Trend", chart_title_style))
                elements.append(img)
                elements.append(Spacer(1, 15))
        except Exception as e:
            # Skip chart if it can't be rendered
            pass
        
        return elements
    
    def _add_cash_section_pdf(self, cash_data: Dict, currency_symbol: str, styles) -> List:
        """Add cash section to PDF."""
        elements = []
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#2E8B57')
        )
        
        elements.append(Paragraph("Cash Position & Runway", heading_style))
        
        current_cash = cash_data.get('current_cash', 0)
        runway_months = cash_data.get('runway_months', 0)
        status = cash_data.get('status', 'unknown')
        
        elements.append(Paragraph(f"Current Cash Position: {currency_symbol}{current_cash:,.0f}", styles['Normal']))
        
        if status == 'profitable':
            elements.append(Paragraph(f"Cash Runway: {INFINITY} (Profitable)", styles['Normal']))
        else:
            elements.append(Paragraph(f"Cash Runway: {runway_months:.1f} months", styles['Normal']))
        
        elements.append(Paragraph(f"Status: {status.title()}", styles['Normal']))
        elements.append(Spacer(1, 15))
        
        # Add Cash Position chart if available
        try:
            charts = self._generate_chart_images({}, {}, {}, {}, 'USD')
            if 'cash_overview' in charts and charts['cash_overview']:
                # Decode base64 image
                image_data = base64.b64decode(charts['cash_overview'].split(',')[1])
                image_buffer = io.BytesIO(image_data)
                
                # Add chart to PDF
                img = Image(image_buffer, width=5*inch, height=2.5*inch)
                chart_title_style = ParagraphStyle(
                    'ChartTitle',
                    parent=styles['Normal'],
                    fontSize=12,
                    spaceAfter=8,
                    spaceBefore=10,
                    textColor=colors.HexColor('#2E8B57'),
                    fontName='Helvetica-Bold'
                )
                elements.append(Paragraph("Cash Position Trend", chart_title_style))
                elements.append(img)
                elements.append(Spacer(1, 15))
        except Exception as e:
            # Skip chart if it can't be rendered
            pass
        
        return elements
    
    def _add_entity_section_pdf(self, entity_data: Dict, currency_symbol: str, styles) -> List:
        """Add entity comparison section to PDF."""
        elements = []
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#2E8B57')
        )
        
        elements.append(Paragraph("Entity Performance", heading_style))
        
        if 'totals' in entity_data:
            totals = entity_data['totals']
            elements.append(Paragraph(f"EMEA Total Revenue: {currency_symbol}{totals['emea_total']:,.0f} ({totals['emea_percentage']:.1f}%)", styles['Normal']))
            elements.append(Paragraph(f"ParentCo Total Revenue: {currency_symbol}{totals['parentco_total']:,.0f} ({totals['parentco_percentage']:.1f}%)", styles['Normal']))
            elements.append(Paragraph(f"Combined Revenue: {currency_symbol}{totals['emea_total'] + totals['parentco_total']:,.0f}", styles['Normal']))
        
        elements.append(Spacer(1, 15))
        
        # Add Entity Comparison chart if available
        try:
            charts = self._generate_chart_images({}, {}, {}, entity_data, 'USD')
            if 'entity_comparison' in charts and charts['entity_comparison']:
                # Decode base64 image
                image_data = base64.b64decode(charts['entity_comparison'].split(',')[1])
                image_buffer = io.BytesIO(image_data)
                
                # Add chart to PDF
                img = Image(image_buffer, width=5*inch, height=2.5*inch)
                chart_title_style = ParagraphStyle(
                    'ChartTitle',
                    parent=styles['Normal'],
                    fontSize=12,
                    spaceAfter=8,
                    spaceBefore=10,
                    textColor=colors.HexColor('#2E8B57'),
                    fontName='Helvetica-Bold'
                )
                elements.append(Paragraph("Revenue by Entity", chart_title_style))
                elements.append(img)
                elements.append(Spacer(1, 15))
        except Exception as e:
            # Skip chart if it can't be rendered
            pass
        
        return elements
    
    def _add_charts_section_pdf(self, charts: Dict, styles) -> List:
        """Add charts section to PDF."""
        elements = []
        
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=colors.HexColor('#2E8B57')
        )
        
        elements.append(PageBreak())
        elements.append(Paragraph("Financial Charts", heading_style))
        
        # Add charts as images
        for chart_name, chart_data in charts.items():
            if chart_data:
                try:
                    # Decode base64 image
                    image_data = base64.b64decode(chart_data.split(',')[1])
                    image_buffer = io.BytesIO(image_data)
                    
                    # Add chart to PDF
                    img = Image(image_buffer, width=6*inch, height=3*inch)
                    elements.append(Paragraph(chart_name.replace('_', ' ').title(), styles['Normal']))
                    elements.append(img)
                    elements.append(Spacer(1, 20))
                except Exception as e:
                    elements.append(Paragraph(f"Chart {chart_name} could not be rendered", styles['Normal']))
        
        return elements
    
    def _add_charts_inline_pdf(self, charts: Dict, styles) -> List:
        """Add charts inline with sections to PDF."""
        elements = []
        
        # Create styled chart title
        chart_title_style = ParagraphStyle(
            'ChartTitle',
            parent=styles['Normal'],
            fontSize=12,
            spaceAfter=8,
            spaceBefore=10,
            textColor=colors.HexColor('#2E8B57'),
            fontName='Helvetica-Bold'
        )
        
        # Add key charts inline with better spacing
        chart_count = 0
        for chart_name, chart_data in charts.items():
            if chart_data and chart_count < 3:  # Limit to 3 key charts to avoid clutter
                try:
                    # Decode base64 image
                    image_data = base64.b64decode(chart_data.split(',')[1])
                    image_buffer = io.BytesIO(image_data)
                    
                    # Add chart to PDF with smaller size for inline display
                    img = Image(image_buffer, width=5*inch, height=2.5*inch)
                    elements.append(Spacer(1, 10))
                    # Fix EBITDA capitalization
                    chart_title = chart_name.replace('_', ' ').title()
                    if 'Ebitda' in chart_title:
                        chart_title = chart_title.replace('Ebitda', 'EBITDA')
                    elements.append(Paragraph(chart_title, chart_title_style))
                    elements.append(img)
                    elements.append(Spacer(1, 15))
                    chart_count += 1
                except Exception as e:
                    # Skip charts that can't be rendered
                    continue
        
        return elements
    
    def display_pdf_export_option(self):
        """Display enhanced PDF export option in Streamlit with automatic PDF generation."""
        st.sidebar.markdown("---")
        st.sidebar.subheader(f"{DOCUMENT} Executive Report")
        
        currency = st.sidebar.selectbox(
            "Report Currency",
            options=['USD', 'EUR'],
            index=0,
            help="Select currency for financial metrics display"
        )
        
        if st.sidebar.button("Generate PDF Report", use_container_width=True):
            with st.spinner("Generating comprehensive executive PDF report with charts..."):
                try:
                    pdf_bytes = self.generate_pdf_report(currency)
                    
                    if pdf_bytes:
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        filename = f"cfo_executive_report_{currency}_{timestamp}.pdf"
                        
                        st.sidebar.download_button(
                            label=f"{DOCUMENT} Download PDF Report",
                            data=pdf_bytes,
                            file_name=filename,
                            mime="application/pdf",
                            use_container_width=True
                        )
                        
                        st.sidebar.success(f"{CHECK_MARK} PDF report generated successfully!")
                        st.sidebar.info(f"{CHART_BAR} Professional PDF includes comprehensive financial analysis in {currency}")
                    else:
                        st.sidebar.error("Failed to generate PDF report")
                        
                except Exception as e:
                    st.sidebar.error(f"Error generating PDF: {str(e)}")
                    st.sidebar.info("Please ensure all data is available and try again.")
        
        st.sidebar.markdown("*Professional PDF report with embedded charts ready for executive presentation*")
        st.sidebar.markdown("*No manual conversion required - direct PDF download*")


