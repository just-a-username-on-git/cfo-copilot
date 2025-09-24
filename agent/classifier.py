"""Question classification module for CFO Copilot."""

import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import pandas as pd


class QuestionClassifier:
    """Classifies user questions into financial intents and extracts parameters."""
    
    def __init__(self):
        self.intent_keywords = {
            'revenue': ['revenue', 'sales', 'income', 'top line', 'topline'],
            'revenue_vs_budget': ['revenue vs budget', 'revenue versus budget', 'actual vs budget revenue',
                                 'budget vs actual revenue', 'revenue variance', 'revenue comparison',
                                 'actual vs budget', 'budget vs actual', 'actual versus budget',
                                 'budget versus actual', 'revenue trends', 'budget trends',
                                 'summary metric cards', 'summary cards'],
            'entity_comparison': ['compare', 'comparison', 'vs', 'versus', 'emea vs parentco', 'parentco vs emea',
                                'entity comparison', 'entity breakdown', 'by entity'],
            'gross_margin': ['gross margin', 'margin', 'profitability', 'gross profit margin', 'gm'],
            'opex': ['opex', 'operating expenses', 'operating costs', 'expenses', 'costs breakdown'],
            'ebitda': ['ebitda', 'earnings', 'operating profit', 'operating income'],
            'cash_runway': ['cash runway', 'runway', 'burn rate', 'cash burn', 'how long', 'cash position']
        }
        
        self.time_keywords = {
            'months': ['january', 'february', 'march', 'april', 'may', 'june',
                      'july', 'august', 'september', 'october', 'november', 'december',
                      'jan', 'feb', 'mar', 'apr', 'may', 'jun',
                      'jul', 'aug', 'sep', 'oct', 'nov', 'dec'],
            'periods': ['last 3 months', 'last three months', 'past 3 months', 'recent months',
                       'last quarter', 'this quarter', 'ytd', 'year to date'],
            'trends': ['trend', 'trends', 'over time', 'progression', 'change', 'evolution']
        }
        
        self.chart_keywords = {
            'line_chart': ['trend', 'over time', 'progression', 'change', 'evolution', 'line chart'],
            'bar_chart': ['breakdown', 'comparison', 'vs', 'versus', 'compare', 'bar chart', 'side by side'],
            'metric': ['what is', 'current', 'right now', 'today', 'metric card', 'summary card']
        }
    
    def classify_question(self, question: str) -> Dict:
        """Classify a question and extract relevant parameters."""
        question_lower = question.lower().strip()
        
        # Extract intent
        intent = self._extract_intent(question_lower)
        
        # Extract time parameters
        time_params = self._extract_time_parameters(question_lower)
        
        # Extract chart preference
        chart_type = self._extract_chart_type(question_lower)
        
        # Extract specific entities or filters
        filters = self._extract_filters(question_lower)
        
        return {
            'intent': intent,
            'time_params': time_params,
            'chart_type': chart_type,
            'filters': filters,
            'original_question': question,
            'confidence': self._calculate_confidence(question_lower, intent)
        }
    
    def _extract_intent(self, question: str) -> str:
        """Extract the primary intent from the question."""
        if any(keyword in question for keyword in self.intent_keywords['entity_comparison']):
            if ('emea' in question and 'parentco' in question) or 'entity' in question:
                return 'entity_comparison'
        
        if any(keyword in question for keyword in self.intent_keywords['revenue_vs_budget']):
            return 'revenue_vs_budget'
        
        if any(keyword in question for keyword in self.intent_keywords['ebitda']):
            return 'ebitda'
        
        for intent, keywords in self.intent_keywords.items():
            if intent in ['revenue_vs_budget', 'ebitda', 'entity_comparison']:
                continue
            if any(keyword in question for keyword in keywords):
                return intent
        
        return 'unknown'
    
    def _extract_time_parameters(self, question: str) -> Dict:
        """Extract time-related parameters from the question."""
        time_params = {
            'specific_month': None,
            'specific_year': None,
            'period_type': None,
            'num_months': None
        }
        
        for month in self.time_keywords['months']:
            if re.search(r'\b' + month + r'\b', question):
                time_params['specific_month'] = month
                break
        
        year_match = re.search(r'\b(20\d{2})\b', question)
        if year_match:
            time_params['specific_year'] = year_match.group(1)
        
        month_pattern = re.search(r'\b(?:last|past)\s+(\d+)\s+months?\b', question)
        if month_pattern:
            num_months = int(month_pattern.group(1))
            time_params['period_type'] = f'last_{num_months}_months'
            time_params['num_months'] = num_months
        elif 'last 3 months' in question or 'past 3 months' in question:
            time_params['period_type'] = 'last_3_months'
            time_params['num_months'] = 3
        elif 'last quarter' in question:
            time_params['period_type'] = 'last_quarter'
            time_params['num_months'] = 3
        elif any(keyword in question for keyword in self.time_keywords['trends']):
            time_params['period_type'] = 'trend'
        
        return time_params
    
    def _extract_chart_type(self, question: str) -> str:
        """Determine the most appropriate chart type for the question."""
        if any(keyword in question for keyword in self.chart_keywords['line_chart']):
            return 'line_chart'
        elif any(keyword in question for keyword in self.chart_keywords['bar_chart']):
            return 'bar_chart'
        elif any(keyword in question for keyword in self.chart_keywords['metric']):
            return 'metric'
        
        if 'breakdown' in question or 'category' in question:
            return 'bar_chart'
        elif 'trend' in question or 'over time' in question:
            return 'line_chart'
        else:
            return 'metric'
    
    def _extract_filters(self, question: str) -> Dict:
        """Extract any filtering parameters from the question."""
        filters = {
            'entity': None,
            'currency': 'USD',
            'category': None
        }
        
        if 'usd' in question or 'dollar' in question:
            filters['currency'] = 'USD'
        elif 'eur' in question or 'euro' in question:
            filters['currency'] = 'EUR'
        
        entities_mentioned = []
        if 'parentco' in question or 'parent' in question:
            entities_mentioned.append('ParentCo')
        if 'emea' in question:
            entities_mentioned.append('EMEA')
        
        if len(entities_mentioned) == 2:
            filters['entity'] = 'comparison'
            filters['entities'] = entities_mentioned
        elif len(entities_mentioned) == 1:
            filters['entity'] = entities_mentioned[0]
        else:
            filters['entity'] = None
        
        return filters
    
    def _calculate_confidence(self, question: str, intent: str) -> float:
        """Calculate confidence score for the classification."""
        if intent == 'unknown':
            return 0.0
        
        matching_keywords = 0
        total_keywords = 0
        
        if intent in self.intent_keywords:
            intent_keywords = self.intent_keywords[intent]
            total_keywords = len(intent_keywords)
            matching_keywords = sum(1 for keyword in intent_keywords if keyword in question)
        
        keyword_confidence = matching_keywords / total_keywords if total_keywords > 0 else 0
        
        if intent in self.intent_keywords:
            for keyword in self.intent_keywords[intent]:
                if keyword in question:
                    keyword_confidence = min(1.0, keyword_confidence + 0.5)
        
        return min(1.0, keyword_confidence)
    
    def get_sample_questions(self) -> List[Dict]:
        """Return sample questions for each intent type."""
        return [
            {
                'question': "What was June 2023 revenue vs budget in USD?",
                'intent': 'revenue_vs_budget',
                'description': 'Compare actual vs budget revenue for specific month'
            },
            {
                'question': "Show gross margin trend for the last 3 months",
                'intent': 'gross_margin',
                'description': 'Display gross margin percentage over time'
            },
            {
                'question': "Break down Opex by category for June",
                'intent': 'opex',
                'description': 'Show operating expenses breakdown'
            },
            {
                'question': "What is our cash runway right now?",
                'intent': 'cash_runway',
                'description': 'Calculate current cash runway'
            },
            {
                'question': "Show me EBITDA for the last quarter",
                'intent': 'ebitda',
                'description': 'Display EBITDA calculation'
            }
        ]
    
    def format_month_year(self, month: str, year: str) -> Optional[str]:
        """Format month and year into a standard date string."""
        if not month or not year:
            return None
        
        # Convert month name to number
        month_mapping = {
            'january': '01', 'jan': '01',
            'february': '02', 'feb': '02',
            'march': '03', 'mar': '03',
            'april': '04', 'apr': '04',
            'may': '05',
            'june': '06', 'jun': '06',
            'july': '07', 'jul': '07',
            'august': '08', 'aug': '08',
            'september': '09', 'sep': '09',
            'october': '10', 'oct': '10',
            'november': '11', 'nov': '11',
            'december': '12', 'dec': '12'
        }
        
        month_num = month_mapping.get(month.lower())
        if month_num:
            return f"{year}-{month_num}-01"
        
        return None


class SpacyClassifier:
    """Future implementation using spaCy for more sophisticated NLP."""
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        pass
    
    def classify_question(self, question: str) -> Dict:
        """Future spaCy-based classification implementation."""
        pass