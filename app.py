"""
CFO Copilot - AI-powered financial assistant for CFOs
A Streamlit web app that answers financial questions using CSV data.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from agent.orchestrator import CFOAgent
from agent.pdf_export import PDFExporter
from agent.emojis import *


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    if 'cfo_agent' not in st.session_state:
        st.session_state.cfo_agent = CFOAgent()
    
    if 'pdf_exporter' not in st.session_state:
        st.session_state.pdf_exporter = PDFExporter(st.session_state.cfo_agent)
    
    if 'data_summary' not in st.session_state:
        st.session_state.data_summary = st.session_state.cfo_agent.get_data_summary()


def display_sidebar():
    """Display sidebar with data summary and sample questions."""
    with st.sidebar:
        st.title(f"{CHART_BAR} CFO Copilot")
        st.markdown("---")
        
        # Data summary
        st.subheader(f"{TRENDING_UP} Data Overview")
        data_summary = st.session_state.data_summary
        
        if 'error' in data_summary:
            st.error(f"{CROSS_MARK} Data not available")
        else:
            date_range = data_summary['date_range']
            if date_range[0] and date_range[1]:
                st.write(f"**Period:** {date_range[0].strftime('%Y-%m')} to {date_range[1].strftime('%Y-%m')}")
            
            st.write("**Entities:** " + ", ".join(data_summary['entities']))
            st.write("**Currencies:** " + ", ".join(data_summary['currencies']))
        
        st.markdown("---")
        
        # Sample questions
        st.subheader(f"{LIGHTBULB} Sample Questions")
        sample_questions = st.session_state.cfo_agent.get_sample_questions()
        
        for i, sample in enumerate(sample_questions):
            if st.button(
                sample['question'],
                key=f"sample_{i}",
                help=sample['description'],
                use_container_width=True
            ):
                # Process the sample question directly
                process_user_input(sample['question'])
                st.rerun()
        
        st.markdown("---")
        
        # Available metrics
        st.subheader(f"{CHART_BAR} Available Metrics")
        if 'error' not in data_summary:
            for metric in data_summary['metrics_available']:
                st.write(f"{BULLET} {metric}")
        
        st.markdown("---")
        
        # PDF Export functionality
        st.session_state.pdf_exporter.display_pdf_export_option()
        
        st.markdown("---")
        
        # Clear chat button
        if st.button(f"{TRASH} Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()


def display_welcome_message():
    """Display welcome message when chat is empty."""
    st.markdown(f"""
    # {WAVE} Welcome to CFO Copilot!
    
    I'm your AI-powered financial assistant. I can help you analyze financial data and answer questions about:
    
    - **Revenue vs Budget** comparisons and trends
    - **Entity Comparisons** (EMEA vs ParentCo revenue)
    - **Gross Margin** analysis and trends
    - **Operating Expenses** breakdowns by category
    - **EBITDA** calculations and performance
    - **Cash Runway** and burn rate analysis
    - **Multi-period** trend analysis
    - **Currency Conversion** (USD/EUR with FX rates)
    
    ## {ROCKET} Getting Started
    
    Try asking me questions like:
    - "What was June 2023 revenue vs budget in EUR?"
    - "Compare EMEA vs ParentCo revenue for the last 6 months"
    - "Show gross margin trend for the last 3 months"
    - "Break down Opex by category for June"
    - "What is our EBITDA performance over 6 months?"
    - "What is our cash runway right now?"
    
    You can also click on the sample questions in the sidebar to get started, or generate a comprehensive PDF report!
    """)


def display_chat_messages():
    """Display chat messages from session state."""
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Display chart if this is an assistant message with chart data
            if (message["role"] == "assistant" and 
                "chart_data" in message and 
                message["chart_data"] is not None and
                "chart_function" in message):
                
                try:
                    message["chart_function"](message["chart_data"])
                except Exception as e:
                    st.error(f"Error displaying chart: {str(e)}")


def process_user_input(prompt: str):
    """Process user input and generate response."""
    # Add user message to chat
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Process question with agent
    with st.chat_message("assistant"):
        with st.spinner("Analyzing your question..."):
            response = st.session_state.cfo_agent.process_question(prompt)
        
        # Display response text
        st.markdown(response['response_text'])
        
        # Display chart if available
        if response.get('chart_data') and response.get('chart_function'):
            try:
                response['chart_function'](response['chart_data'])
            except Exception as e:
                st.error(f"Error displaying chart: {str(e)}")
        
        # Add assistant response to session state
        assistant_message = {
            "role": "assistant", 
            "content": response['response_text']
        }
        
        # Include chart data for re-rendering
        if response.get('chart_data') and response.get('chart_function'):
            assistant_message["chart_data"] = response['chart_data']
            assistant_message["chart_function"] = response['chart_function']
        
        st.session_state.messages.append(assistant_message)


def main():
    """Main Streamlit app function."""
    # Page configuration
    st.set_page_config(
        page_title="CFO Copilot",
        page_icon=CHART_BAR,
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize session state
    initialize_session_state()
    
    # Display sidebar
    display_sidebar()
    
    # Main content area
    if not st.session_state.messages:
        display_welcome_message()
    else:
        display_chat_messages()
    
    # Chat input
    if prompt := st.chat_input("Ask me about your financial data..."):
        process_user_input(prompt)


if __name__ == "__main__":
    main()