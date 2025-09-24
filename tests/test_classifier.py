"""
Tests for question classification functionality.
"""

import pytest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.classifier import QuestionClassifier


class TestQuestionClassifier:
    """Test suite for QuestionClassifier class."""
    
    @pytest.fixture
    def classifier(self):
        """Create QuestionClassifier instance."""
        return QuestionClassifier()
    
    def test_revenue_vs_budget_classification(self, classifier):
        """Test classification of revenue vs budget questions."""
        questions = [
            "What was June 2023 revenue vs budget in USD?",
            "Show me revenue versus budget for last month",
            "Compare actual vs budget revenue",
            "Revenue variance analysis"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'revenue_vs_budget'
            assert result['confidence'] > 0.0
    
    def test_revenue_classification(self, classifier):
        """Test classification of general revenue questions."""
        questions = [
            "What was the revenue in June?",
            "Show me sales figures",
            "Total income for the quarter",
            "Top line performance"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'revenue'
            assert result['confidence'] > 0.0
    
    def test_gross_margin_classification(self, classifier):
        """Test classification of gross margin questions."""
        questions = [
            "Show gross margin trend for the last 3 months",
            "What is our profitability?",
            "Gross profit margin analysis",
            "GM performance"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'gross_margin'
            assert result['confidence'] > 0.0
    
    def test_opex_classification(self, classifier):
        """Test classification of OpEx questions."""
        questions = [
            "Break down Opex by category for June",
            "Operating expenses analysis",
            "Show me the costs breakdown",
            "What are our operating costs?"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'opex'
            assert result['confidence'] > 0.0
    
    def test_ebitda_classification(self, classifier):
        """Test classification of EBITDA questions."""
        questions = [
            "Show me EBITDA for the last quarter",
            "What are our earnings?",
            "Operating profit analysis",
            "Operating income trend"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'ebitda'
            assert result['confidence'] > 0.0
    
    def test_cash_runway_classification(self, classifier):
        """Test classification of cash runway questions."""
        questions = [
            "What is our cash runway right now?",
            "How long will our cash last?",
            "Cash burn analysis",
            "What's our runway?"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'cash_runway'
            assert result['confidence'] > 0.0
    
    def test_time_parameter_extraction(self, classifier):
        """Test extraction of time parameters from questions."""
        # Test specific month and year
        result = classifier.classify_question("What was June 2023 revenue?")
        assert result['time_params']['specific_month'] == 'june'
        assert result['time_params']['specific_year'] == '2023'
        
        # Test last 3 months
        result = classifier.classify_question("Show trend for the last 3 months")
        assert result['time_params']['period_type'] == 'last_3_months'
        assert result['time_params']['num_months'] == 3
        
        # Test trend keywords
        result = classifier.classify_question("Show revenue trend over time")
        assert result['time_params']['period_type'] == 'trend'
    
    def test_chart_type_extraction(self, classifier):
        """Test extraction of chart type preferences."""
        # Line chart indicators
        result = classifier.classify_question("Show trend over time")
        assert result['chart_type'] == 'line_chart'
        
        # Bar chart indicators
        result = classifier.classify_question("Compare revenue vs budget")
        assert result['chart_type'] == 'bar_chart'
        
        # Metric indicators
        result = classifier.classify_question("What is current revenue?")
        assert result['chart_type'] == 'metric'
        
        # Breakdown should default to bar chart
        result = classifier.classify_question("Break down expenses by category")
        assert result['chart_type'] == 'bar_chart'
    
    def test_filter_extraction(self, classifier):
        """Test extraction of filters from questions."""
        # Currency filters
        result = classifier.classify_question("Show revenue in USD")
        assert result['filters']['currency'] == 'USD'
        
        result = classifier.classify_question("Revenue in EUR")
        assert result['filters']['currency'] == 'EUR'
        
        # Entity filters
        result = classifier.classify_question("ParentCo revenue analysis")
        assert result['filters']['entity'] == 'ParentCo'
        
        result = classifier.classify_question("EMEA performance")
        assert result['filters']['entity'] == 'EMEA'
    
    def test_unknown_question_classification(self, classifier):
        """Test classification of unknown/unclear questions."""
        unclear_questions = [
            "Hello there",
            "What's the weather like?",
            "Random text that doesn't match any pattern",
            ""
        ]
        
        for question in unclear_questions:
            result = classifier.classify_question(question)
            assert result['intent'] == 'unknown'
            assert result['confidence'] == 0.0
    
    def test_confidence_calculation(self, classifier):
        """Test confidence score calculation."""
        # High confidence - exact keyword match
        result = classifier.classify_question("revenue vs budget")
        assert result['confidence'] > 0.4
        
        # Lower confidence - partial match
        result = classifier.classify_question("show me some revenue stuff")
        assert result['confidence'] > 0.0
        assert result['confidence'] < 1.0
        
        # No confidence - no match
        result = classifier.classify_question("completely unrelated question")
        assert result['confidence'] == 0.0
    
    def test_format_month_year(self, classifier):
        """Test month/year formatting functionality."""
        # Test valid month/year combinations
        assert classifier.format_month_year("june", "2023") == "2023-06-01"
        assert classifier.format_month_year("January", "2024") == "2024-01-01"
        assert classifier.format_month_year("dec", "2022") == "2022-12-01"
        
        # Test invalid inputs
        assert classifier.format_month_year("invalid", "2023") is None
        assert classifier.format_month_year("june", "") is None
        assert classifier.format_month_year("", "2023") is None
    
    def test_sample_questions(self, classifier):
        """Test that sample questions are properly formatted."""
        samples = classifier.get_sample_questions()
        
        assert len(samples) > 0
        
        for sample in samples:
            assert 'question' in sample
            assert 'intent' in sample
            assert 'description' in sample
            
            # Verify that sample questions can be classified correctly
            result = classifier.classify_question(sample['question'])
            assert result['intent'] == sample['intent']
    
    def test_case_insensitive_classification(self, classifier):
        """Test that classification is case insensitive."""
        questions = [
            "WHAT WAS JUNE 2023 REVENUE VS BUDGET?",
            "show gross margin trend",
            "Break Down OPEX By Category"
        ]
        
        for question in questions:
            result = classifier.classify_question(question)
            assert result['intent'] != 'unknown'
            assert result['confidence'] > 0.0
    
    def test_compound_questions(self, classifier):
        """Test classification of more complex, compound questions."""
        # Should prioritize more specific intents
        result = classifier.classify_question("Show me revenue vs budget and gross margin")
        assert result['intent'] == 'revenue_vs_budget'  # More specific than just 'revenue'
        
        result = classifier.classify_question("What's our cash runway and burn rate?")
        assert result['intent'] == 'cash_runway'
    
    def test_classification_structure(self, classifier):
        """Test that classification returns proper structure."""
        result = classifier.classify_question("What was June 2023 revenue?")
        
        # Check required fields
        required_fields = ['intent', 'time_params', 'chart_type', 'filters', 'original_question', 'confidence']
        for field in required_fields:
            assert field in result
        
        # Check time_params structure
        time_param_fields = ['specific_month', 'specific_year', 'period_type', 'num_months']
        for field in time_param_fields:
            assert field in result['time_params']
        
        # Check filters structure
        filter_fields = ['entity', 'currency', 'category']
        for field in filter_fields:
            assert field in result['filters']


if __name__ == '__main__':
    pytest.main([__file__])