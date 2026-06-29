"""
Data Cleaning & Reporting Automation - Complete Application
Run this file to start the app!
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
import sys
import os
import random
import json
from typing import Optional, Dict, Tuple
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# SETUP - Fix Windows encoding
# ============================================================================

# Force UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Create directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
INPUT_DIR = DATA_DIR / 'input'
SAMPLE_DIR = DATA_DIR / 'sample'
OUTPUT_DIR = DATA_DIR / 'output'
LOGS_DIR = BASE_DIR / 'logs'

for dir_path in [DATA_DIR, INPUT_DIR, SAMPLE_DIR, OUTPUT_DIR, LOGS_DIR]:
    dir_path.mkdir(exist_ok=True)

# Setup logging with UTF-8
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'app.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# PART 1: SAMPLE DATA GENERATOR
# ============================================================================

def generate_sample_data(num_rows: int = 500) -> str:
    """
    Auto-generates messy sample data for testing
    Returns: Path to generated file
    """
    logger.info(f"[INFO] Generating {num_rows} rows of sample data...")
    
    # Set seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    # Product data
    products = ['Laptop Pro', 'Smartphone X', 'Tablet Mini', 'Wireless Headphones', 
                '4K Monitor', 'Mechanical Keyboard', 'Gaming Mouse']
    categories = ['Electronics', 'Accessories', 'Computers']
    regions = ['North America', 'Europe', 'Asia Pacific', 'South America']
    sales_reps = ['Alice Johnson', 'Bob Smith', 'Carol White', 'David Brown', 'Eve Davis']
    
    # Generate clean data first
    data = {
        'OrderID': [f'ORD-{i:05d}' for i in range(1, num_rows + 1)],
        'Date': [datetime.now() - pd.Timedelta(days=random.randint(1, 365)) for _ in range(num_rows)],
        'Product': [random.choice(products) for _ in range(num_rows)],
        'Category': [random.choice(categories) for _ in range(num_rows)],
        'Region': [random.choice(regions) for _ in range(num_rows)],
        'SalesRep': [random.choice(sales_reps) for _ in range(num_rows)],
        'Quantity': [random.randint(1, 20) for _ in range(num_rows)],
        'UnitPrice': [round(random.uniform(10, 999), 2) for _ in range(num_rows)],
        'Discount': [round(random.uniform(0, 0.3), 2) for _ in range(num_rows)]
    }
    df = pd.DataFrame(data)
    
    # ===== NOW ADD MESSY STUFF =====
    
    # 1. Missing values (5%)
    for col in ['Category', 'Region', 'Quantity']:
        idx = np.random.choice(df.index, size=int(len(df)*0.05), replace=False)
        df.loc[idx, col] = None
    
    # 2. Duplicates (15 rows)
    dup_idx = np.random.choice(df.index, size=15, replace=False)
    duplicates = df.loc[dup_idx].copy()
    duplicates['OrderID'] = [f'ORD-DUP-{i:05d}' for i in range(len(duplicates))]
    df = pd.concat([df, duplicates], ignore_index=True)
    
    # 3. Inconsistent text (some uppercase)
    mask = np.random.choice([True, False], size=len(df), p=[0.1, 0.9])
    df.loc[mask, 'Product'] = df.loc[mask, 'Product'].str.upper()
    
    # 4. Weird date formats (5%)
    mask = np.random.choice([True, False], size=len(df), p=[0.05, 0.95])
    df.loc[mask, 'Date'] = df.loc[mask, 'Date'].dt.strftime('%d/%m/%Y')
    
    # 5. Outliers (2% - crazy prices)
    mask = np.random.choice([True, False], size=len(df), p=[0.02, 0.98])
    df.loc[mask, 'UnitPrice'] = df.loc[mask, 'UnitPrice'] * 100
    
    # 6. Negative quantities (2%)
    mask = np.random.choice([True, False], size=len(df), p=[0.02, 0.98])
    df.loc[mask, 'Quantity'] = -abs(df.loc[mask, 'Quantity'])
    
    # 7. Extra useless columns
    df['Extra_Notes'] = 'some random text'
    df['Temp_Column'] = np.random.randn(len(df))
    
    # Save
    output_path = SAMPLE_DIR / f'sample_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    df.to_csv(output_path, index=False)
    
    logger.info(f"[OK] Sample data generated: {output_path}")
    logger.info(f"     Shape: {df.shape[0]} rows, {df.shape[1]} columns")
    logger.info(f"     Contains: missing values, duplicates, outliers, inconsistent formatting")
    
    return str(output_path)


# ============================================================================
# PART 2: DATA CLEANER
# ============================================================================

class DataCleaner:
    """Cleans messy data automatically"""
    
    def __init__(self):
        self.cleaning_log = {
            'original_shape': None,
            'final_shape': None,
            'missing_filled': {},
            'duplicates_removed': 0,
            'outliers_capped': 0,
            'fixes_applied': []
        }
    
    def load_data(self, file_path: str) -> pd.DataFrame:
        """Load CSV or Excel file"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        try:
            if file_path.suffix.lower() == '.csv':
                df = pd.read_csv(file_path)
            elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:
                raise ValueError("Only CSV and Excel files supported")
            
            logger.info(f"[OK] Loaded: {file_path.name} ({df.shape[0]} rows, {df.shape[1]} cols)")
            self.cleaning_log['original_shape'] = df.shape
            return df
            
        except Exception as e:
            logger.error(f"[ERROR] Failed to load {file_path}: {e}")
            raise
    
    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run complete cleaning pipeline"""
        logger.info("[INFO] Starting data cleaning...")
        
        # Track original size for duplicate removal
        original_len = len(df)
        
        # STEP 1: Standardize dates - FIXED VERSION
        for col in df.select_dtypes(include=['object']).columns:
            try:
                # Check if column contains date-like strings
                sample = df[col].dropna().head(10)
                if len(sample) > 0:
                    # Try to convert to datetime
                    test_convert = pd.to_datetime(sample, errors='coerce')
                    if test_convert.notna().sum() > len(sample) * 0.5:  # At least 50% convert successfully
                        df[col] = pd.to_datetime(df[col], errors='coerce')
                        self.cleaning_log['fixes_applied'].append(f"Standardized dates in {col}")
                        logger.info(f"   [OK] Standardized dates in '{col}'")
            except:
                pass
        
        # STEP 2: Standardize text (strip whitespace, title case)
        for col in df.select_dtypes(include=['object']).columns:
            if col not in ['OrderID', 'CustomerID', 'Email']:  # Skip IDs
                try:
                    df[col] = df[col].astype(str).str.strip()
                    df[col] = df[col].str.title()
                    self.cleaning_log['fixes_applied'].append(f"Standardized text in {col}")
                except:
                    pass
        
        # STEP 3: Handle missing values
        for col in df.columns:
            if df[col].isnull().sum() > 0:
                if df[col].dtype in ['float64', 'int64']:
                    fill_value = df[col].median()
                else:
                    fill_value = df[col].mode()[0] if not df[col].mode().empty else 'Unknown'
                
                null_count = df[col].isnull().sum()
                df[col].fillna(fill_value, inplace=True)
                self.cleaning_log['missing_filled'][col] = {'count': null_count, 'with': str(fill_value)}
                logger.info(f"   [FIX] Filled {null_count} missing values in '{col}' with '{fill_value}'")
        
        # STEP 4: Remove duplicates
        if 'OrderID' in df.columns:
            df = df.drop_duplicates(subset=['OrderID'], keep='first')
        else:
            df = df.drop_duplicates()
        
        self.cleaning_log['duplicates_removed'] = original_len - len(df)
        if self.cleaning_log['duplicates_removed'] > 0:
            logger.info(f"   [FIX] Removed {self.cleaning_log['duplicates_removed']} duplicate rows")
        
        # STEP 5: Fix negative quantities
        if 'Quantity' in df.columns:
            neg_qty = (df['Quantity'] < 0).sum()
            if neg_qty > 0:
                df['Quantity'] = df['Quantity'].abs()
                logger.info(f"   [FIX] Fixed {neg_qty} negative quantities")
                self.cleaning_log['fixes_applied'].append(f"Fixed {neg_qty} negative quantities")
        
        # STEP 6: Cap outliers in numeric columns
        for col in df.select_dtypes(include=['float64', 'int64']).columns:
            if col not in ['OrderID', 'CustomerID', 'Year', 'Month']:
                try:
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower = Q1 - 1.5 * IQR
                    upper = Q3 + 1.5 * IQR
                    
                    outliers = ((df[col] < lower) | (df[col] > upper)).sum()
                    if outliers > 0:
                        df[col] = df[col].clip(lower=lower, upper=upper)
                        logger.info(f"   [FIX] Capped {outliers} outliers in '{col}'")
                        self.cleaning_log['outliers_capped'] += outliers
                        self.cleaning_log['fixes_applied'].append(f"Capped {outliers} outliers in {col}")
                except:
                    pass
        
        # STEP 7: Remove useless columns
        useless_cols = [col for col in df.columns if 'extra' in col.lower() or 'temp' in col.lower() or 'notes' in col.lower()]
        if useless_cols:
            df = df.drop(columns=useless_cols)
            logger.info(f"   [FIX] Removed useless columns: {useless_cols}")
            self.cleaning_log['fixes_applied'].append(f"Removed columns: {useless_cols}")
        
        # STEP 8: Calculate Total Amount (if we have Quantity and UnitPrice)
        if 'Quantity' in df.columns and 'UnitPrice' in df.columns:
            discount_col = 'Discount' if 'Discount' in df.columns else 0
            if isinstance(discount_col, str):
                df['TotalAmount'] = df['Quantity'] * df['UnitPrice'] * (1 - df[discount_col].fillna(0))
            else:
                df['TotalAmount'] = df['Quantity'] * df['UnitPrice']
            logger.info("   [OK] Added 'TotalAmount' column")
        
        # STEP 9: Add time dimensions (if we have Date)
        if 'Date' in df.columns and pd.api.types.is_datetime64_any_dtype(df['Date']):
            df['Year'] = df['Date'].dt.year
            df['Month'] = df['Date'].dt.month
            df['DayOfWeek'] = df['Date'].dt.day_name()
            logger.info("   [OK] Added time dimensions: Year, Month, DayOfWeek")
        
        self.cleaning_log['final_shape'] = df.shape
        logger.info(f"[OK] Cleaning complete! Final shape: {df.shape}")
        
        return df
    
    def get_report(self) -> Dict:
        """Get cleaning summary report"""
        return self.cleaning_log


# ============================================================================
# PART 3: REPORT GENERATOR
# ============================================================================

def generate_html_report(df: pd.DataFrame, cleaning_report: Dict, output_path: str) -> str:
    """Generate beautiful HTML report with charts"""
    
    logger.info("[INFO] Generating HTML report...")
    
    try:
        import plotly.express as px
    except ImportError:
        logger.warning("Plotly not installed. Installing...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "plotly"])
        import plotly.express as px
        
    # Calculate metrics
    total_revenue = df['TotalAmount'].sum() if 'TotalAmount' in df.columns else 0
    total_orders = df.shape[0]
    unique_products = df['Product'].nunique() if 'Product' in df.columns else 0
    avg_order = df['TotalAmount'].mean() if 'TotalAmount' in df.columns else 0
    
    # Create figures
    figures = {}
    
    # 1. Revenue trend (if date available)
    if 'Date' in df.columns and 'TotalAmount' in df.columns and pd.api.types.is_datetime64_any_dtype(df['Date']):
        try:
            daily = df.groupby('Date')['TotalAmount'].sum().reset_index()
            fig1 = px.line(daily, x='Date', y='TotalAmount', 
                           title='Daily Revenue Trend',
                           labels={'TotalAmount': 'Revenue ($)', 'Date': 'Date'})
            figures['revenue_trend'] = fig1.to_html(full_html=False, include_plotlyjs='cdn')
        except:
            pass
    
    # 2. Top products
    if 'Product' in df.columns and 'TotalAmount' in df.columns:
        try:
            top_products = df.groupby('Product')['TotalAmount'].sum().sort_values(ascending=False).head(10)
            fig2 = px.bar(x=top_products.values, y=top_products.index, 
                          orientation='h',
                          title='Top 10 Products by Revenue',
                          labels={'x': 'Revenue ($)', 'y': 'Product'})
            figures['top_products'] = fig2.to_html(full_html=False, include_plotlyjs='cdn')
        except:
            pass
    
    # 3. Regional breakdown
    if 'Region' in df.columns and 'TotalAmount' in df.columns:
        try:
            regional = df.groupby('Region')['TotalAmount'].sum().reset_index()
            fig3 = px.pie(regional, values='TotalAmount', names='Region',
                          title='Sales by Region')
            figures['regional'] = fig3.to_html(full_html=False, include_plotlyjs='cdn')
        except:
            pass
    
    # 4. Quantity distribution
    if 'Quantity' in df.columns:
        try:
            fig4 = px.histogram(df, x='Quantity', nbins=30,
                               title='Order Quantity Distribution')
            figures['quantity'] = fig4.to_html(full_html=False, include_plotlyjs='cdn')
        except:
            pass
    
    # Prepare HTML
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Data Cleaning Report</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #0a0a1a;
                color: #ffffff;
                padding: 20px;
            }}
            .container {{
                max-width: 1400px;
                margin: 0 auto;
                background: #1a1a2e;
                border-radius: 20px;
                padding: 30px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.5);
            }}
            .header {{
                border-bottom: 2px solid #4a9eff;
                padding-bottom: 20px;
                margin-bottom: 30px;
            }}
            .header h1 {{
                font-size: 2.5em;
                background: linear-gradient(135deg, #4a9eff, #6c5ce7);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            .header .subtitle {{
                color: #8892b0;
                margin-top: 5px;
            }}
            .metrics {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin: 30px 0;
            }}
            .metric {{
                background: #16213e;
                padding: 20px;
                border-radius: 15px;
                text-align: center;
                border-left: 4px solid #4a9eff;
            }}
            .metric .value {{
                font-size: 2em;
                font-weight: bold;
                color: #4a9eff;
            }}
            .metric .label {{
                color: #8892b0;
                margin-top: 5px;
                font-size: 0.9em;
            }}
            .charts {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
                gap: 30px;
                margin: 30px 0;
            }}
            .chart {{
                background: #16213e;
                border-radius: 15px;
                padding: 20px;
            }}
            .cleaning-log {{
                background: #16213e;
                border-radius: 15px;
                padding: 20px;
                margin: 30px 0;
            }}
            .cleaning-log h2 {{
                color: #4a9eff;
                margin-bottom: 15px;
            }}
            .cleaning-log ul {{
                list-style: none;
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 10px;
            }}
            .cleaning-log li {{
                background: #0a0a1a;
                padding: 10px 15px;
                border-radius: 10px;
                border-left: 3px solid #4a9eff;
            }}
            .footer {{
                margin-top: 40px;
                text-align: center;
                color: #8892b0;
                border-top: 1px solid #16213e;
                padding-top: 20px;
                font-size: 0.9em;
            }}
            .badge {{
                display: inline-block;
                background: #4a9eff;
                color: white;
                padding: 2px 10px;
                border-radius: 20px;
                font-size: 0.8em;
                margin-left: 10px;
            }}
            @media (max-width: 768px) {{
                .charts {{ grid-template-columns: 1fr; }}
                .metrics {{ grid-template-columns: 1fr 1fr; }}
                .container {{ padding: 15px; }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Data Cleaning & Analysis Report</h1>
                <div class="subtitle">
                    Generated on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}
                    <span class="badge">{df.shape[0]:,} rows</span>
                    <span class="badge">{df.shape[1]} columns</span>
                </div>
            </div>
            
            <div class="metrics">
                <div class="metric">
                    <div class="value">${total_revenue:,.0f}</div>
                    <div class="label">Total Revenue</div>
                </div>
                <div class="metric">
                    <div class="value">{total_orders:,}</div>
                    <div class="label">Total Records</div>
                </div>
                <div class="metric">
                    <div class="value">{unique_products}</div>
                    <div class="label">Unique Products</div>
                </div>
                <div class="metric">
                    <div class="value">${avg_order:,.2f}</div>
                    <div class="label">Avg Order Value ($)</div>
                </div>
            </div>
            
            <div class="cleaning-log">
                <h2>Data Cleaning Summary</h2>
                <ul>
                    <li>Original: {cleaning_report.get('original_shape', ['N/A'])[0]:,} rows x {cleaning_report.get('original_shape', ['N/A'])[1]} cols</li>
                    <li>Final: {cleaning_report.get('final_shape', ['N/A'])[0]:,} rows x {cleaning_report.get('final_shape', ['N/A'])[1]} cols</li>
                    <li>Duplicates removed: {cleaning_report.get('duplicates_removed', 0)}</li>
                    <li>Outliers capped: {cleaning_report.get('outliers_capped', 0)}</li>
                    <li>Fixes applied: {len(cleaning_report.get('fixes_applied', []))}</li>
                </ul>
            </div>
            
            <div class="charts">
                {''.join([f'<div class="chart">{fig}</div>' for fig in figures.values()])}
            </div>
            
            <div class="footer">
                <p>Automated Data Cleaning & Reporting System</p>
                <p style="font-size: 0.8em; margin-top: 5px;">Powered by Python, Pandas & Plotly</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    # Save HTML
    output_path = Path(output_path)
    output_path.write_text(html_template, encoding='utf-8')
    logger.info(f"[OK] HTML report saved: {output_path}")
    
    return str(output_path)


def generate_excel_report(df: pd.DataFrame, output_path: str) -> str:
    """Generate Excel report with multiple sheets"""
    
    logger.info("[INFO] Generating Excel report...")
    
    output_path = Path(output_path)
    
    try:
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Sheet 1: Cleaned Data
            df.to_excel(writer, sheet_name='Cleaned Data', index=False)
            
            # Sheet 2: Summary
            summary = pd.DataFrame({
                'Metric': ['Total Rows', 'Total Columns', 'Total Revenue', 'Avg Order Value'],
                'Value': [
                    df.shape[0],
                    df.shape[1],
                    f"${df['TotalAmount'].sum():,.2f}" if 'TotalAmount' in df.columns else 'N/A',
                    f"${df['TotalAmount'].mean():,.2f}" if 'TotalAmount' in df.columns else 'N/A'
                ]
            })
            summary.to_excel(writer, sheet_name='Summary', index=False)
            
            # Sheet 3: Product Performance
            if 'Product' in df.columns and 'TotalAmount' in df.columns:
                product_perf = df.groupby('Product').agg({
                    'TotalAmount': 'sum',
                    'Quantity': 'sum' if 'Quantity' in df.columns else 'count'
                }).sort_values('TotalAmount', ascending=False)
                product_perf.to_excel(writer, sheet_name='Product Performance')
            
            # Sheet 4: Regional Breakdown
            if 'Region' in df.columns and 'TotalAmount' in df.columns:
                regional = df.groupby('Region')['TotalAmount'].agg(['sum', 'mean', 'count']).reset_index()
                regional.columns = ['Region', 'Total Revenue', 'Avg Order', 'Order Count']
                regional.to_excel(writer, sheet_name='Regional Breakdown', index=False)
        
        logger.info(f"[OK] Excel report saved: {output_path}")
    except Exception as e:
        logger.warning(f"[WARNING] Could not create Excel report: {e}")
        # Try alternative method
        try:
            df.to_excel(output_path, index=False)
            logger.info(f"[OK] Basic Excel saved (without extra sheets): {output_path}")
        except Exception as e2:
            logger.error(f"[ERROR] Failed to create Excel: {e2}")
            return str(output_path) + ".failed"
    
    return str(output_path)


# ============================================================================
# PART 4: MAIN APPLICATION
# ============================================================================

def process_file(file_path: str) -> Dict:
    """
    Main function: Process any CSV/Excel file
    Returns: Dictionary with results
    """
    
    logger.info("="*60)
    logger.info("STARTING DATA PROCESSING")
    logger.info("="*60)
    
    file_path = Path(file_path)
    
    # 1. Load data
    cleaner = DataCleaner()
    df = cleaner.load_data(file_path)
    
    if df.empty:
        raise ValueError("File is empty!")
    
    # 2. Clean data
    cleaned_df = cleaner.clean(df)
    cleaning_report = cleaner.get_report()
    
    # 3. Generate outputs
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = file_path.stem
    
    # Save cleaned data
    cleaned_path = OUTPUT_DIR / f"{base_name}_cleaned_{timestamp}.csv"
    cleaned_df.to_csv(cleaned_path, index=False)
    
    # Generate HTML report
    html_path = generate_html_report(cleaned_df, cleaning_report, 
                                     OUTPUT_DIR / f"{base_name}_report_{timestamp}.html")
    
    # Generate Excel report
    excel_path = generate_excel_report(cleaned_df,
                                       OUTPUT_DIR / f"{base_name}_report_{timestamp}.xlsx")
    
    # Save cleaning log
    log_path = OUTPUT_DIR / f"{base_name}_log_{timestamp}.json"
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(cleaning_report, f, indent=2, default=str)
    
    logger.info("="*60)
    logger.info("PROCESSING COMPLETE!")
    logger.info("="*60)
    logger.info(f"Cleaned data: {cleaned_path}")
    logger.info(f"HTML Report: {html_path}")
    logger.info(f"Excel Report: {excel_path}")
    logger.info(f"Cleaning log: {log_path}")
    
    return {
        'cleaned_data': cleaned_path,
        'html_report': html_path,
        'excel_report': excel_path,
        'log': log_path,
        'cleaning_report': cleaning_report,
        'dataframe': cleaned_df
    }


def interactive_mode():
    """Interactive menu for the application"""
    
    print("\n" + "="*60)
    print("DATA CLEANING & REPORTING AUTOMATION")
    print("="*60)
    print("\nWhat would you like to do?")
    print("1. Generate sample data (auto-create messy data)")
    print("2. Clean a CSV/Excel file")
    print("3. Clean all files in the input folder")
    print("4. Exit")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    if choice == '1':
        # Generate sample data
        try:
            num_rows = input("Number of rows (default: 500): ").strip()
            num_rows = int(num_rows) if num_rows else 500
            file_path = generate_sample_data(num_rows)
            print(f"\n[OK] Sample data generated: {file_path}")
            print("\nYou can find it in: data/sample/")
            print("This file contains: missing values, duplicates, outliers, inconsistent data")
            
            # Ask if they want to process it
            process_now = input("\nProcess this file now? (y/n): ").strip().lower()
            if process_now == 'y':
                process_file(file_path)
                
        except Exception as e:
            logger.error(f"[ERROR] Error: {e}")
            print(f"\n[ERROR] {e}")
    
    elif choice == '2':
        # Clean a single file
        print("\nFiles in input folder:")
        input_files = list(INPUT_DIR.glob('*'))
        if input_files:
            for i, f in enumerate(input_files, 1):
                print(f"   {i}. {f.name}")
        else:
            print("   (No files found. Use option 1 to generate sample data)")
        
        file_name = input("\nEnter file name (or full path): ").strip()
        if file_name:
            # Check if it's in input folder
            file_path = INPUT_DIR / file_name
            if not file_path.exists():
                file_path = Path(file_name)
            
            if file_path.exists():
                process_file(file_path)
            else:
                print(f"[ERROR] File not found: {file_path}")
    
    elif choice == '3':
        # Clean all files in input folder
        input_files = list(INPUT_DIR.glob('*'))
        if not input_files:
            print("[ERROR] No files found in data/input/")
            print("   Use option 1 to generate sample data first")
            return
        
        print(f"\nFound {len(input_files)} files. Processing all...")
        for file_path in input_files:
            try:
                print(f"\n--- Processing: {file_path.name} ---")
                process_file(file_path)
            except Exception as e:
                logger.error(f"[ERROR] Failed to process {file_path.name}: {e}")
    
    elif choice == '4':
        print("Goodbye!")
        sys.exit(0)
    
    else:
        print("[ERROR] Invalid choice. Please try again.")


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Main entry point"""
    
    # Check if file provided as argument
    if len(sys.argv) > 1:
        # Command line mode
        file_path = sys.argv[1]
        try:
            process_file(file_path)
        except Exception as e:
            logger.error(f"[ERROR] Error: {e}")
            sys.exit(1)
    else:
        # Interactive mode
        while True:
            try:
                interactive_mode()
                input("\nPress Enter to continue...")
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                logger.error(f"[ERROR] Unexpected error: {e}")
                print(f"\n[ERROR] {e}")
                input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()