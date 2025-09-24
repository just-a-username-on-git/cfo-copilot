# CFO Copilot

An AI-powered financial assistant that helps CFOs analyze financial data and answer questions using natural language. Built with Streamlit and designed to provide quick insights from CSV financial data.

## Features

- **Natural Language Queries**: Ask questions in plain English about your financial data
- **Revenue Analysis**: Compare actual vs budget revenue with variance calculations
- **Gross Margin Trends**: Track profitability over time with visual charts
- **Operating Expenses**: Break down OpEx by category and analyze spending patterns
- **EBITDA Calculations**: Monitor earnings and operational performance
- **Cash Runway Analysis**: Understand burn rate and cash position
- **Interactive Charts**: Built-in Streamlit visualizations for all metrics
- **Multi-Currency Support**: Automatic currency conversion using FX rates

## Requirements

- Python 3.12+
- Streamlit
- Pandas
- NumPy
- pytest (for testing)
- plotly
- kaleido
- reportlab

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd cfo-copilot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify data files**
   Ensure the following CSV files are in the `fixtures/` directory:
   - `actuals.csv` - Monthly actual financial data
   - `budget.csv` - Monthly budget data
   - `fx.csv` - Currency exchange rates
   - `cash.csv` - Monthly cash balances

## Usage

### Running the Application

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

### Sample Questions

Try asking questions like:

- **Revenue Analysis**
  - "What was June 2023 revenue vs budget in USD?"
  - "Show me revenue for the last quarter"

- **Profitability**
  - "Show gross margin trend for the last 3 months"
  - "What's our gross margin percentage?"

- **Expenses**
  - "Break down Opex by category for June"
  - "Show operating expenses trend"

- **Performance**
  - "What is our EBITDA for the last quarter?"
  - "Show me earnings analysis"

- **Cash Management**
  - "What is our cash runway right now?"
  - "How long will our cash last?"

### Using the Interface

1. **Sidebar**: Contains data overview, sample questions, and available metrics
2. **Chat Interface**: Type your questions in natural language
3. **Sample Questions**: Click on sidebar examples to get started quickly
4. **Charts**: Interactive visualizations appear automatically with responses

## Data Format

### Required CSV Files

#### actuals.csv
```csv
month,entity,account_category,amount,currency
2023-01,ParentCo,Revenue,380000,USD
2023-01,ParentCo,COGS,57000,USD
2023-01,ParentCo,Opex:Marketing,76000,USD
```

#### budget.csv
```csv
month,entity,account_category,amount,currency
2023-01,ParentCo,Revenue,400000,USD
2023-01,ParentCo,COGS,56000,USD
```

#### fx.csv
```csv
month,currency,rate_to_usd
2023-01,USD,1
2023-01,EUR,1.085
```

#### cash.csv
```csv
month,entity,cash_usd
2023-01,Consolidated,6000000
```

### Supported Account Categories

- **Revenue**: Top-line sales and income
- **COGS**: Cost of Goods Sold
- **Opex:*** : Operating expenses (Marketing, Sales, R&D, Admin, etc.)

## Testing

Run the test suite to verify functionality:

```bash
# Run all tests
pytest

# Run specific test files
pytest tests/test_metrics.py
pytest tests/test_classifier.py

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=agent
```

### Test Coverage

The test suite covers:
- Financial metrics calculations
- Question classification accuracy
- Data loading and processing
- Edge cases and error handling



### Environment Variables

No environment variables required for basic operation.

### Data Directory

By default, the application looks for CSV files in the `fixtures/` directory. This can be configured by modifying the `data_dir` parameter in `app.py`.


### Sample Questions

See `TEST_QUESTIONS.md`

### Local Production

```bash
# Install  dependencies
pip install -r requirements.txt

# Run with production settings
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

### Potential Issues

1. **"Data not available" error**
   - Verify CSV files exist in `fixtures/` directory
   - Check CSV file format matches expected schema
   - Ensure date formats are YYYY-MM-DD

2. **Import errors**
   - Verify all dependencies are installed: `pip install -r requirements.txt`
   - Check Python version is 3.12+

3. **Chart display issues**
   - Refresh the browser page
   - Check browser console for JavaScript errors



## Future Enhancements

- **spaCy Integration**: Upgrade from keyword matching to advanced NLP
- **Real-time Data**: Connect to live financial systems
- **Advanced Analytics**: Forecasting and trend analysis

