"""
P&L Data Classifier and Parser
Processes and categorizes P&L line items from various formats
"""

import re
from typing import Dict, List, Optional
import pandas as pd
import pdfplumber
from pathlib import Path
import structlog

logger = structlog.get_logger()


class PNLClassifier:
    """Classifies P&L line items into standard categories"""

    def __init__(self):
        self.logger = logger.bind(classifier='pnl')

        # Define category mappings with keywords
        self.category_mappings = {
            'Rental Revenue': [
                'rental income', 'rent income', 'unit rental', 'storage rental',
                'rental rev', 'rent rev', 'monthly rent', 'base rent',
                'rental', 'rents collected', 'gross rental'
            ],
            'Fee Revenue (net)': [
                'late fee', 'admin fee', 'lock fee', 'merchandise',
                'tenant insurance', 'insurance commission', 'truck rental',
                'administrative fee', 'application fee', 'processing fee',
                'other fee', 'ancillary', 'retail', 'supplies'
            ],
            'Other Revenue': [
                'other income', 'miscellaneous income', 'misc income',
                'other rev', 'miscellaneous rev', 'auction proceeds',
                'auction income', 'interest income'
            ],
            'Insurance': [
                'property insurance', 'liability insurance', 'general liability',
                'insurance expense', 'insurance premium', 'property & casualty',
                'hazard insurance', 'flood insurance', 'umbrella policy'
            ],
            'Property Tax': [
                'property tax', 'real estate tax', 'county tax', 'ad valorem',
                'property taxes', 'real estate taxes', 're tax', 'tax assessment'
            ],
            'Utilities': [
                'utilities', 'electric', 'electricity', 'power', 'water',
                'sewer', 'gas', 'trash', 'waste', 'garbage', 'internet',
                'phone', 'telephone', 'cable', 'utility expense'
            ],
            'Repairs & Maintenance': [
                'repair', 'maintenance', 'r&m', 'r & m', 'repair and maintenance',
                'repairs and maintenance', 'hvac', 'plumbing', 'electrical repair',
                'grounds', 'landscaping', 'snow removal', 'pest control',
                'cleaning', 'janitorial', 'supplies and maintenance'
            ],
            'Management Fees': [
                'management fee', 'property management', 'management expense',
                'managing fee', 'pm fee', 'management', 'offsite management'
            ],
            'Payroll': [
                'payroll', 'salary', 'salaries', 'wage', 'wages', 'employee',
                'labor', 'staff', 'personnel', 'compensation', 'benefits',
                'payroll tax', 'employee benefit', 'workers comp', 'fica',
                'employment tax', 'onsite manager', 'manager salary'
            ],
            'Marketing': [
                'marketing', 'advertising', 'promotion', 'promotional',
                'marketing expense', 'advertising expense', 'online marketing',
                'signage', 'yellow pages', 'google ads', 'facebook ads',
                'website', 'seo', 'lead generation'
            ],
            'Professional Fees': [
                'professional fee', 'legal', 'legal fee', 'attorney',
                'accounting', 'accounting fee', 'audit', 'consulting',
                'professional service', 'bookkeeping', 'cpa', 'tax prep',
                'tax preparation', 'advisory'
            ],
            'Miscellaneous': [
                'miscellaneous', 'other expense', 'misc expense', 'other',
                'bank fee', 'bank charge', 'credit card fee', 'dues',
                'subscription', 'license', 'permit', 'registration'
            ],
            'Reserves': [
                'reserve', 'replacement reserve', 'capital reserve',
                'capex reserve', 'maintenance reserve', 'repair reserve'
            ]
        }

        # Common line items to skip
        self.skip_items = [
            'total', 'subtotal', 'net income', 'noi', 'ebitda',
            'gross profit', 'operating income', 'net operating',
            'income before', 'income after'
        ]

    def process_pnl(self, file_path: str) -> Dict:
        """
        Process P&L file (CSV or PDF) and categorize line items

        Args:
            file_path: Path to P&L file

        Returns:
            Dict with categorized line items and summary
        """
        file_path = Path(file_path)
        self.logger.info("Processing P&L file", file=str(file_path))

        if file_path.suffix.lower() == '.csv':
            return self._process_csv(file_path)
        elif file_path.suffix.lower() == '.pdf':
            return self._process_pdf(file_path)
        else:
            # Try to read as CSV by default
            try:
                return self._process_csv(file_path)
            except:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")

    def _process_csv(self, file_path: Path) -> Dict:
        """Process CSV P&L file"""
        try:
            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError("Could not read CSV with any common encoding")

            return self._process_dataframe(df)

        except Exception as e:
            self.logger.error("CSV processing failed", error=str(e))
            raise

    def _process_pdf(self, file_path: Path) -> Dict:
        """Process PDF P&L file"""
        try:
            all_data = []

            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract tables
                    tables = page.extract_tables()
                    for table in tables:
                        if table:
                            df = pd.DataFrame(table[1:], columns=table[0])
                            all_data.append(df)

                    # Also extract text for non-table data
                    text = page.extract_text()
                    if text:
                        lines = text.split('\n')
                        text_data = self._parse_text_lines(lines)
                        if text_data:
                            all_data.extend(text_data)

            if all_data:
                # Combine all dataframes
                combined_df = pd.concat(all_data, ignore_index=True)
                return self._process_dataframe(combined_df)
            else:
                return {'line_items': [], 'total_revenue': 0, 'total_expenses': 0}

        except Exception as e:
            self.logger.error("PDF processing failed", error=str(e))
            raise

    def _parse_text_lines(self, lines: List[str]) -> List[Dict]:
        """Parse text lines for P&L data"""
        parsed_items = []

        for line in lines:
            # Look for lines with dollar amounts
            amount_match = re.search(r'\$?\s*([\d,]+(?:\.\d{2})?)', line)
            if amount_match:
                amount_str = amount_match.group(1).replace(',', '')
                try:
                    amount = float(amount_str)

                    # Extract description (everything before the amount)
                    description = line[:amount_match.start()].strip()

                    if description and not self._should_skip(description):
                        parsed_items.append({
                            'description': description,
                            'amount': amount
                        })
                except ValueError:
                    continue

        return parsed_items

    def _process_dataframe(self, df: pd.DataFrame) -> Dict:
        """Process dataframe containing P&L data"""
        line_items = []
        total_revenue = 0
        total_expenses = 0

        # Identify description and amount columns
        desc_col = self._find_description_column(df)
        amount_col = self._find_amount_column(df)

        if desc_col is None or amount_col is None:
            self.logger.warning("Could not identify P&L columns")
            return {'line_items': [], 'total_revenue': 0, 'total_expenses': 0}

        # Process each row
        for idx, row in df.iterrows():
            description = str(row[desc_col]).strip()

            # Skip if empty or should be skipped
            if not description or description == 'nan' or self._should_skip(description):
                continue

            # Parse amount
            amount = self._parse_amount(row[amount_col])
            if amount is None:
                continue

            # Categorize the line item
            category = self._categorize_item(description)

            line_items.append({
                'description': description,
                'category': category,
                'amount': amount
            })

            # Track totals
            if category in ['Rental Revenue', 'Fee Revenue (net)', 'Other Revenue']:
                total_revenue += amount
            else:
                total_expenses += abs(amount)

        self.logger.info("P&L processing complete",
                        items=len(line_items),
                        revenue=total_revenue,
                        expenses=total_expenses)

        return {
            'line_items': line_items,
            'total_revenue': total_revenue,
            'total_expenses': total_expenses,
            'noi': total_revenue - total_expenses
        }

    def _find_description_column(self, df: pd.DataFrame) -> Optional[str]:
        """Find the column containing line item descriptions"""
        # Common column names for descriptions
        desc_patterns = [
            'description', 'account', 'line item', 'item', 'category',
            'expense', 'revenue', 'name', 'detail'
        ]

        for col in df.columns:
            col_lower = str(col).lower()
            if any(pattern in col_lower for pattern in desc_patterns):
                return col

        # If no match, check first column (often descriptions)
        if len(df.columns) > 0:
            first_col = df.columns[0]
            # Check if it contains text
            sample = df[first_col].dropna().head(5)
            if all(isinstance(v, str) or pd.isna(v) for v in sample):
                return first_col

        return None

    def _find_amount_column(self, df: pd.DataFrame) -> Optional[str]:
        """Find the column containing amounts"""
        # Common column names for amounts
        amount_patterns = [
            'amount', 'total', 'actual', 'ytd', 'current', 'period',
            'balance', 'debit', 'credit', '$'
        ]

        for col in df.columns:
            col_lower = str(col).lower()
            if any(pattern in col_lower for pattern in amount_patterns):
                # Verify it contains numeric data
                sample = df[col].dropna().head(5)
                if any(self._parse_amount(v) is not None for v in sample):
                    return col

        # Check for columns with dollar signs or numbers
        for col in df.columns:
            sample = df[col].dropna().head(5).astype(str)
            if any('$' in str(v) or re.search(r'\d+', str(v)) for v in sample):
                return col

        return None

    def _parse_amount(self, value) -> Optional[float]:
        """Parse amount from various formats"""
        if pd.isna(value):
            return None

        value_str = str(value).strip()

        # Remove currency symbols and whitespace
        value_str = re.sub(r'[$,\s]', '', value_str)

        # Handle parentheses for negative numbers
        if '(' in value_str and ')' in value_str:
            value_str = '-' + value_str.replace('(', '').replace(')', '')

        # Handle CR/DR notations
        if value_str.endswith('CR'):
            value_str = value_str[:-2]
        elif value_str.endswith('DR'):
            value_str = '-' + value_str[:-2]

        try:
            return float(value_str)
        except ValueError:
            return None

    def _should_skip(self, description: str) -> bool:
        """Check if line item should be skipped"""
        desc_lower = description.lower()
        return any(skip in desc_lower for skip in self.skip_items)

    def _categorize_item(self, description: str) -> str:
        """
        Categorize a line item based on its description

        Args:
            description: Line item description

        Returns:
            Category name
        """
        desc_lower = description.lower()

        # Check each category's keywords
        best_match = None
        best_score = 0

        for category, keywords in self.category_mappings.items():
            # Count matching keywords
            score = sum(1 for keyword in keywords if keyword in desc_lower)

            # Boost score for exact matches
            for keyword in keywords:
                if keyword == desc_lower:
                    score += 3
                elif desc_lower.startswith(keyword):
                    score += 2

            if score > best_score:
                best_score = score
                best_match = category

        # Default to Miscellaneous if no match
        if best_score == 0:
            return 'Miscellaneous'

        return best_match

    def generate_summary_report(self, processed_data: Dict) -> str:
        """Generate a summary report of the P&L classification"""
        report = []
        report.append("P&L CLASSIFICATION SUMMARY")
        report.append("=" * 50)
        report.append(f"Total Line Items: {len(processed_data['line_items'])}")
        report.append(f"Total Revenue: ${processed_data['total_revenue']:,.2f}")
        report.append(f"Total Expenses: ${processed_data['total_expenses']:,.2f}")
        report.append(f"NOI: ${processed_data['noi']:,.2f}")
        report.append("")
        report.append("CATEGORIZED LINE ITEMS:")
        report.append("-" * 50)

        # Group by category
        categories = {}
        for item in processed_data['line_items']:
            cat = item['category']
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)

        for category, items in sorted(categories.items()):
            total = sum(item['amount'] for item in items)
            report.append(f"\n{category}: ${total:,.2f}")
            for item in items:
                report.append(f"  - {item['description']}: ${item['amount']:,.2f}")

        return '\n'.join(report)