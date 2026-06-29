"""
powerbi_export.py - Export data for Power BI
"""

import pandas as pd
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def export_to_powerbi(df: pd.DataFrame, output_dir: str = "data/output") -> str:
    """
    Export cleaned data for Power BI with star schema
    
    Args:
        df: Cleaned DataFrame
        output_dir: Output directory
    
    Returns:
        Path to exported file
    """
    
    logger.info("Exporting data for Power BI...")
    
    pbi_df = df.copy()
    
    # 1. Handle dates
    if 'Date' in pbi_df.columns:
        pbi_df['Date'] = pd.to_datetime(pbi_df['Date'], errors='coerce')
        pbi_df['Year'] = pbi_df['Date'].dt.year
        pbi_df['Month'] = pbi_df['Date'].dt.month
        pbi_df['MonthName'] = pbi_df['Date'].dt.strftime('%B')
        pbi_df['Quarter'] = pbi_df['Date'].dt.quarter
    
    # 2. Ensure numeric columns
    for col in ['Quantity', 'UnitPrice', 'Discount', 'TotalAmount']:
        if col in pbi_df.columns:
            pbi_df[col] = pd.to_numeric(pbi_df[col], errors='coerce').fillna(0)
    
    # 3. Clean text
    for col in ['Product', 'Category', 'Region', 'SalesRep']:
        if col in pbi_df.columns:
            pbi_df[col] = pbi_df[col].astype(str).str.strip().str.title()
    
    # 4. Create date dimension
    if 'Date' in pbi_df.columns and not pbi_df['Date'].isna().all():
        date_min = pbi_df['Date'].min()
        date_max = pbi_df['Date'].max()
        
        date_dim = pd.DataFrame({
            'Date': pd.date_range(start=date_min, end=date_max)
        })
        date_dim['Year'] = date_dim['Date'].dt.year
        date_dim['Month'] = date_dim['Date'].dt.month
        date_dim['MonthName'] = date_dim['Date'].dt.strftime('%B')
        date_dim['Quarter'] = date_dim['Date'].dt.quarter
        date_dim['DayOfWeek'] = date_dim['Date'].dt.day_name()
    else:
        date_dim = None
    
    # 5. Create product dimension
    if 'Product' in pbi_df.columns:
        product_dim = pbi_df[['Product']].drop_duplicates().copy()
        product_dim['ProductID'] = range(1, len(product_dim) + 1)
    else:
        product_dim = None
    
    # 6. Save
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = Path(output_dir) / f"powerbi_ready_{timestamp}.xlsx"
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        pbi_df.to_excel(writer, sheet_name='FactSales', index=False)
        
        if date_dim is not None:
            date_dim.to_excel(writer, sheet_name='DimDate', index=False)
        
        if product_dim is not None:
            product_dim.to_excel(writer, sheet_name='DimProduct', index=False)
        
        # Documentation
        docs = pd.DataFrame({
            'Table': ['FactSales', 'DimDate', 'DimProduct'],
            'Description': [
                'Main sales transactions',
                'Date dimension for time intelligence',
                'Product dimension for filtering'
            ]
        })
        docs.to_excel(writer, sheet_name='Documentation', index=False)
    
    logger.info(f"✅ Power BI export: {output_path}")
    
    # Also save CSV
    csv_path = Path(output_dir) / f"powerbi_ready_{timestamp}.csv"
    pbi_df.to_csv(csv_path, index=False)
    logger.info(f"✅ CSV version: {csv_path}")
    
    return str(output_path)


def get_powerbi_instructions() -> str:
    """Get Power BI import instructions"""
    
    return """
    ============================================================
    POWER BI IMPORT INSTRUCTIONS
    ============================================================
    
    1. Open Power BI Desktop
    
    2. Get Data:
       Click 'Get Data' → 'Excel'
       Select the exported file
    
    3. Load all sheets:
       - FactSales (main data)
       - DimDate (date dimension)
       - DimProduct (product dimension)
    
    4. Create Relationships:
       - FactSales[Date] → DimDate[Date]
       - FactSales[Product] → DimProduct[Product]
    
    5. Create Measures (DAX):
    Total Revenue = SUM(FactSales[TotalAmount])
    Total Orders = COUNT(FactSales[OrderID])
    Avg Order = AVERAGE(FactSales[TotalAmount])

    
6. Create Visuals:
- Revenue by Month (Line chart)
- Revenue by Region (Pie chart)
- Top Products (Bar chart)
- KPI Cards

7. Publish to Power BI Service (optional)

============================================================
"""