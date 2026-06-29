"""
Data Cleaning Dashboard - Streamlit Web Application
Run with: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import json
import base64
from io import BytesIO

# Page config
st.set_page_config(
    page_title="Data Cleaning Dashboard",
    page_icon="🧹",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# SIDEBAR - Navigation & Controls
# ============================================================================

st.sidebar.title("🧹 Data Cleaning Dashboard")
st.sidebar.markdown("---")

# Load data option
st.sidebar.subheader("📂 Data Source")
data_source = st.sidebar.radio(
    "Choose data source:",
    ["Generate Sample Data", "Upload CSV/Excel", "Use Existing Cleaned Data"]
)

# File uploader
uploaded_file = None
if data_source == "Upload CSV/Excel":
    uploaded_file = st.sidebar.file_uploader(
        "Upload your file",
        type=['csv', 'xlsx', 'xls']
    )

# Sample data size
sample_size = 500
if data_source == "Generate Sample Data":
    sample_size = st.sidebar.number_input(
        "Number of rows:",
        min_value=50,
        max_value=5000,
        value=500,
        step=50
    )

# Auto-clean toggle
auto_clean = st.sidebar.checkbox("Auto-clean data on load", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Export Options")
if st.sidebar.button("📥 Export Cleaned CSV"):
    st.sidebar.success("Export feature coming soon!")

if st.sidebar.button("📊 Export to Power BI"):
    st.sidebar.info("Generating Power BI file...")


# ============================================================================
# MAIN CONTENT
# ============================================================================

st.title("🧹 Data Cleaning & Reporting Dashboard")
st.markdown("*Visualize, clean, and understand your data in real-time*")
st.markdown("---")

# Initialize session state
if 'df_original' not in st.session_state:
    st.session_state.df_original = None
if 'df_cleaned' not in st.session_state:
    st.session_state.df_cleaned = None
if 'cleaning_report' not in st.session_state:
    st.session_state.cleaning_report = None
if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False


# ============================================================================
# DATA LOADING FUNCTIONS
# ============================================================================

def generate_sample_data(num_rows):
    """Generate messy sample data"""
    np.random.seed(42)
    
    products = ['Laptop Pro', 'Smartphone X', 'Tablet Mini', 'Wireless Headphones', 
                '4K Monitor', 'Mechanical Keyboard', 'Gaming Mouse']
    categories = ['Electronics', 'Accessories', 'Computers']
    regions = ['North America', 'Europe', 'Asia Pacific', 'South America']
    sales_reps = ['Alice Johnson', 'Bob Smith', 'Carol White', 'David Brown', 'Eve Davis']
    
    data = {
        'OrderID': [f'ORD-{i:05d}' for i in range(1, num_rows + 1)],
        'Date': [datetime.now() - pd.Timedelta(days=np.random.randint(1, 365)) for _ in range(num_rows)],
        'Product': [np.random.choice(products) for _ in range(num_rows)],
        'Category': [np.random.choice(categories) for _ in range(num_rows)],
        'Region': [np.random.choice(regions) for _ in range(num_rows)],
        'SalesRep': [np.random.choice(sales_reps) for _ in range(num_rows)],
        'Quantity': [np.random.randint(1, 20) for _ in range(num_rows)],
        'UnitPrice': [round(np.random.uniform(10, 999), 2) for _ in range(num_rows)],
        'Discount': [round(np.random.uniform(0, 0.3), 2) for _ in range(num_rows)]
    }
    df = pd.DataFrame(data)
    
    # Add messiness
    for col in ['Category', 'Region', 'Quantity']:
        idx = np.random.choice(df.index, size=int(len(df)*0.05), replace=False)
        df.loc[idx, col] = None
    
    dup_idx = np.random.choice(df.index, size=15, replace=False)
    duplicates = df.loc[dup_idx].copy()
    duplicates['OrderID'] = [f'ORD-DUP-{i:05d}' for i in range(len(duplicates))]
    df = pd.concat([df, duplicates], ignore_index=True)
    
    mask = np.random.choice([True, False], size=len(df), p=[0.1, 0.9])
    df.loc[mask, 'Product'] = df.loc[mask, 'Product'].str.upper()
    
    mask = np.random.choice([True, False], size=len(df), p=[0.05, 0.95])
    df.loc[mask, 'Date'] = df.loc[mask, 'Date'].dt.strftime('%d/%m/%Y')
    
    mask = np.random.choice([True, False], size=len(df), p=[0.02, 0.98])
    df.loc[mask, 'UnitPrice'] = df.loc[mask, 'UnitPrice'] * 100
    
    mask = np.random.choice([True, False], size=len(df), p=[0.02, 0.98])
    df.loc[mask, 'Quantity'] = -abs(df.loc[mask, 'Quantity'])
    
    df['Extra_Notes'] = 'some random text'
    df['Temp_Column'] = np.random.randn(len(df))
    
    return df


def clean_data(df):
    """Clean the data and return cleaned version + report"""
    cleaned = df.copy()
    report = {
        'original_shape': df.shape,
        'fixes': [],
        'missing_filled': {},
        'duplicates_removed': 0,
        'outliers_capped': 0
    }
    
    original_len = len(cleaned)
    
    # Standardize dates
    for col in cleaned.select_dtypes(include=['object']).columns:
        try:
            test_convert = pd.to_datetime(cleaned[col].dropna().head(10), errors='coerce')
            if len(test_convert) > 0 and test_convert.notna().sum() > len(test_convert) * 0.5:
                cleaned[col] = pd.to_datetime(cleaned[col], errors='coerce')
                report['fixes'].append(f"Standardized dates in {col}")
        except:
            pass
    
    # Standardize text
    for col in cleaned.select_dtypes(include=['object']).columns:
        if col not in ['OrderID', 'CustomerID', 'Email']:
            try:
                cleaned[col] = cleaned[col].astype(str).str.strip().str.title()
                report['fixes'].append(f"Standardized text in {col}")
            except:
                pass
    
    # Handle missing values
    for col in cleaned.columns:
        if cleaned[col].isnull().sum() > 0:
            if cleaned[col].dtype in ['float64', 'int64']:
                fill_value = cleaned[col].median()
            else:
                fill_value = cleaned[col].mode()[0] if not cleaned[col].mode().empty else 'Unknown'
            null_count = cleaned[col].isnull().sum()
            cleaned[col].fillna(fill_value, inplace=True)
            report['missing_filled'][col] = {'count': null_count, 'with': str(fill_value)}
    
    # Remove duplicates
    if 'OrderID' in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=['OrderID'], keep='first')
    else:
        cleaned = cleaned.drop_duplicates()
    report['duplicates_removed'] = original_len - len(cleaned)
    
    # Fix negative quantities
    if 'Quantity' in cleaned.columns:
        neg_qty = (cleaned['Quantity'] < 0).sum()
        if neg_qty > 0:
            cleaned['Quantity'] = cleaned['Quantity'].abs()
            report['fixes'].append(f"Fixed {neg_qty} negative quantities")
    
    # Cap outliers
    for col in cleaned.select_dtypes(include=['float64', 'int64']).columns:
        if col not in ['OrderID', 'CustomerID', 'Year', 'Month']:
            try:
                Q1 = cleaned[col].quantile(0.25)
                Q3 = cleaned[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - 1.5 * IQR
                upper = Q3 + 1.5 * IQR
                outliers = ((cleaned[col] < lower) | (cleaned[col] > upper)).sum()
                if outliers > 0:
                    cleaned[col] = cleaned[col].clip(lower=lower, upper=upper)
                    report['outliers_capped'] += outliers
                    report['fixes'].append(f"Capped {outliers} outliers in {col}")
            except:
                pass
    
    # Remove useless columns
    useless_cols = [col for col in cleaned.columns if 'extra' in col.lower() or 'temp' in col.lower() or 'notes' in col.lower()]
    if useless_cols:
        cleaned = cleaned.drop(columns=useless_cols)
        report['fixes'].append(f"Removed columns: {useless_cols}")
    
    # Calculate Total Amount
    if 'Quantity' in cleaned.columns and 'UnitPrice' in cleaned.columns:
        discount_col = 'Discount' if 'Discount' in cleaned.columns else 0
        if isinstance(discount_col, str):
            cleaned['TotalAmount'] = cleaned['Quantity'] * cleaned['UnitPrice'] * (1 - cleaned[discount_col].fillna(0))
        else:
            cleaned['TotalAmount'] = cleaned['Quantity'] * cleaned['UnitPrice']
        report['fixes'].append("Added TotalAmount column")
    
    # Add time dimensions
    if 'Date' in cleaned.columns and pd.api.types.is_datetime64_any_dtype(cleaned['Date']):
        cleaned['Year'] = cleaned['Date'].dt.year
        cleaned['Month'] = cleaned['Date'].dt.month
        cleaned['DayOfWeek'] = cleaned['Date'].dt.day_name()
        report['fixes'].append("Added time dimensions")
    
    report['final_shape'] = cleaned.shape
    
    return cleaned, report


def compare_dataframes(df1, df2):
    """Compare original and cleaned dataframes"""
    comparison = {
        'rows_removed': len(df1) - len(df2),
        'columns_removed': len(df1.columns) - len(df2.columns),
        'nulls_removed': df1.isnull().sum().sum() - df2.isnull().sum().sum(),
        'new_columns': [col for col in df2.columns if col not in df1.columns]
    }
    return comparison


# ============================================================================
# LOAD DATA
# ============================================================================

if data_source == "Generate Sample Data":
    if st.sidebar.button("🔄 Generate Sample Data"):
        with st.spinner("Generating sample data..."):
            df = generate_sample_data(sample_size)
            st.session_state.df_original = df.copy()
            if auto_clean:
                cleaned, report = clean_data(df)
                st.session_state.df_cleaned = cleaned
                st.session_state.cleaning_report = report
            else:
                st.session_state.df_cleaned = df.copy()
                st.session_state.cleaning_report = None
            st.session_state.data_loaded = True
        st.success(f"✅ Generated {len(df)} rows of sample data!")

elif data_source == "Upload CSV/Excel" and uploaded_file is not None:
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        st.session_state.df_original = df.copy()
        if auto_clean:
            cleaned, report = clean_data(df)
            st.session_state.df_cleaned = cleaned
            st.session_state.cleaning_report = report
        else:
            st.session_state.df_cleaned = df.copy()
            st.session_state.cleaning_report = None
        st.session_state.data_loaded = True
        st.success(f"✅ Loaded {len(df)} rows from {uploaded_file.name}")
    except Exception as e:
        st.error(f"❌ Error loading file: {e}")

elif data_source == "Use Existing Cleaned Data":
    # Look for cleaned files in output folder
    output_dir = Path("data/output")
    if output_dir.exists():
        cleaned_files = list(output_dir.glob("*_cleaned_*.csv"))
        if cleaned_files:
            selected_file = st.sidebar.selectbox(
                "Select a cleaned file:",
                [f.name for f in cleaned_files]
            )
            if st.sidebar.button("📂 Load Selected"):
                df = pd.read_csv(output_dir / selected_file)
                st.session_state.df_cleaned = df
                st.session_state.df_original = df.copy()  # No original for comparison
                st.session_state.data_loaded = True
                st.success(f"✅ Loaded {len(df)} rows")
        else:
            st.sidebar.info("No cleaned files found. Generate or upload data first.")


# ============================================================================
# DASHBOARD - Show Data
# ============================================================================

if st.session_state.data_loaded:
    df_original = st.session_state.df_original
    df_cleaned = st.session_state.df_cleaned
    cleaning_report = st.session_state.cleaning_report
    
    # ===== TOP METRICS =====
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("📊 Total Rows", f"{len(df_cleaned):,}")
    with col2:
        st.metric("📋 Total Columns", f"{len(df_cleaned.columns)}")
    with col3:
        total_revenue = df_cleaned['TotalAmount'].sum() if 'TotalAmount' in df_cleaned.columns else 0
        st.metric("💰 Total Revenue", f"${total_revenue:,.2f}")
    with col4:
        avg_order = df_cleaned['TotalAmount'].mean() if 'TotalAmount' in df_cleaned.columns else 0
        st.metric("📈 Avg Order Value", f"${avg_order:,.2f}")
    with col5:
        unique_products = df_cleaned['Product'].nunique() if 'Product' in df_cleaned.columns else 0
        st.metric("🏷️ Unique Products", f"{unique_products}")
    
    st.markdown("---")
    
    # ===== COMPARISON SECTION =====
    if cleaning_report:
        st.subheader("🔍 Data Cleaning Summary")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.info(f"**Original Shape**\n\n{df_original.shape[0]:,} rows × {df_original.shape[1]} cols")
        with col2:
            st.success(f"**Cleaned Shape**\n\n{df_cleaned.shape[0]:,} rows × {df_cleaned.shape[1]} cols")
        with col3:
            st.warning(f"**Duplicates Removed**\n\n{cleaning_report.get('duplicates_removed', 0):,}")
        with col4:
            st.warning(f"**Outliers Capped**\n\n{cleaning_report.get('outliers_capped', 0):,}")
        
        # Missing values fixed
        if cleaning_report.get('missing_filled'):
            st.write("**Missing Values Fixed:**")
            missing_df = pd.DataFrame([
                {'Column': col, 'Count': info['count'], 'Filled With': info['with']}
                for col, info in cleaning_report['missing_filled'].items()
            ])
            st.dataframe(missing_df, use_container_width=True)
        
        # Fixes applied
        if cleaning_report.get('fixes'):
            st.write("**Fixes Applied:**")
            fixes_df = pd.DataFrame({
                'Fix': cleaning_report['fixes']
            })
            st.dataframe(fixes_df, use_container_width=True)
    
    st.markdown("---")
    
    # ===== TABS =====
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Visualizations", 
        "📋 Data Preview", 
        "📈 Statistics",
        "🔬 Compare Before/After",
        "📥 Export"
    ])
    
    # ===== TAB 1: VISUALIZATIONS =====
    with tab1:
        st.subheader("📊 Interactive Visualizations")
        
        # Row 1: Revenue Trend + Top Products
        col1, col2 = st.columns(2)
        
        with col1:
            if 'Date' in df_cleaned.columns and 'TotalAmount' in df_cleaned.columns:
                if pd.api.types.is_datetime64_any_dtype(df_cleaned['Date']):
                    daily = df_cleaned.groupby('Date')['TotalAmount'].sum().reset_index()
                    fig = px.line(daily, x='Date', y='TotalAmount',
                                  title='📈 Revenue Trend',
                                  labels={'TotalAmount': 'Revenue ($)'})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Date column not in datetime format")
        
        with col2:
            if 'Product' in df_cleaned.columns and 'TotalAmount' in df_cleaned.columns:
                top_products = df_cleaned.groupby('Product')['TotalAmount'].sum().sort_values(ascending=False).head(10)
                fig = px.bar(x=top_products.values, y=top_products.index,
                             orientation='h',
                             title='🏆 Top 10 Products',
                             labels={'x': 'Revenue ($)'})
                st.plotly_chart(fig, use_container_width=True)
        
        # Row 2: Regional + Quantity
        col1, col2 = st.columns(2)
        
        with col1:
            if 'Region' in df_cleaned.columns and 'TotalAmount' in df_cleaned.columns:
                regional = df_cleaned.groupby('Region')['TotalAmount'].sum().reset_index()
                fig = px.pie(regional, values='TotalAmount', names='Region',
                             title='🌍 Sales by Region')
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            if 'Quantity' in df_cleaned.columns:
                fig = px.histogram(df_cleaned, x='Quantity', nbins=30,
                                   title='📦 Quantity Distribution')
                st.plotly_chart(fig, use_container_width=True)
        
        # Row 3: Monthly Sales
        if 'Date' in df_cleaned.columns and 'TotalAmount' in df_cleaned.columns:
            if pd.api.types.is_datetime64_any_dtype(df_cleaned['Date']):
                df_cleaned['MonthName'] = df_cleaned['Date'].dt.strftime('%B')
                monthly = df_cleaned.groupby('MonthName')['TotalAmount'].sum().reset_index()
                fig = px.bar(monthly, x='MonthName', y='TotalAmount',
                             title='📊 Monthly Sales',
                             labels={'TotalAmount': 'Revenue ($)'})
                st.plotly_chart(fig, use_container_width=True)
    
    # ===== TAB 2: DATA PREVIEW =====
    with tab2:
        st.subheader("📋 Cleaned Data Preview")
        st.dataframe(df_cleaned, use_container_width=True, height=400)
        
        st.subheader("📋 Column Information")
        col_info = pd.DataFrame({
            'Column': df_cleaned.columns,
            'Type': df_cleaned.dtypes.astype(str),
            'Non-Null': df_cleaned.count().values,
            'Nulls': df_cleaned.isnull().sum().values,
            'Unique': df_cleaned.nunique().values
        })
        st.dataframe(col_info, use_container_width=True)
    
    # ===== TAB 3: STATISTICS =====
    with tab3:
        st.subheader("📈 Statistical Summary")
        
        # Numeric columns
        numeric_cols = df_cleaned.select_dtypes(include=['float64', 'int64']).columns
        if len(numeric_cols) > 0:
            st.write("**Numeric Columns:**")
            st.dataframe(df_cleaned[numeric_cols].describe(), use_container_width=True)
        
        # Categorical columns
        cat_cols = df_cleaned.select_dtypes(include=['object']).columns
        if len(cat_cols) > 0:
            st.write("**Categorical Columns:**")
            cat_stats = []
            for col in cat_cols:
                cat_stats.append({
                    'Column': col,
                    'Unique Values': df_cleaned[col].nunique(),
                    'Most Common': df_cleaned[col].mode()[0] if not df_cleaned[col].mode().empty else '',
                    'Most Common Count': df_cleaned[col].value_counts().iloc[0] if len(df_cleaned[col].value_counts()) > 0 else 0
                })
            st.dataframe(pd.DataFrame(cat_stats), use_container_width=True)
    
    # ===== TAB 4: COMPARE =====
    with tab4:
        st.subheader("🔬 Before vs After Comparison")
        
        # Show side by side
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Before (Original)**")
            st.dataframe(df_original.head(10), use_container_width=True)
        
        with col2:
            st.write("**After (Cleaned)**")
            st.dataframe(df_cleaned.head(10), use_container_width=True)
        
        # Data quality comparison
        st.subheader("📊 Data Quality Comparison")
        
        quality_metrics = {
            'Metric': ['Total Rows', 'Total Columns', 'Missing Values', 'Duplicate Rows'],
            'Before': [
                len(df_original),
                len(df_original.columns),
                df_original.isnull().sum().sum(),
                len(df_original) - len(df_original.drop_duplicates())
            ],
            'After': [
                len(df_cleaned),
                len(df_cleaned.columns),
                df_cleaned.isnull().sum().sum(),
                len(df_cleaned) - len(df_cleaned.drop_duplicates())
            ]
        }
        quality_df = pd.DataFrame(quality_metrics)
        st.dataframe(quality_df, use_container_width=True)
    
    # ===== TAB 5: EXPORT =====
    with tab5:
        st.subheader("📥 Export Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # CSV Export
            csv = df_cleaned.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📄 Download CSV",
                data=csv,
                file_name=f"cleaned_data_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        
        with col2:
            # Excel Export
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df_cleaned.to_excel(writer, sheet_name='Cleaned Data', index=False)
                
                # Add summary sheet
                summary = pd.DataFrame({
                    'Metric': ['Total Rows', 'Total Columns', 'Total Revenue'],
                    'Value': [
                        len(df_cleaned),
                        len(df_cleaned.columns),
                        f"${df_cleaned['TotalAmount'].sum():,.2f}" if 'TotalAmount' in df_cleaned.columns else 'N/A'
                    ]
                })
                summary.to_excel(writer, sheet_name='Summary', index=False)
            output.seek(0)
            
            st.download_button(
                label="📊 Download Excel",
                data=output,
                file_name=f"cleaned_data_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        
        with col3:
            # Power BI Export
            if st.button("📊 Export for Power BI"):
                st.info("Power BI export file generated!")
                # Power BI specific columns
                pbi_df = df_cleaned.copy()
                if 'Date' in pbi_df.columns and pd.api.types.is_datetime64_any_dtype(pbi_df['Date']):
                    pbi_df['Year'] = pbi_df['Date'].dt.year
                    pbi_df['Month'] = pbi_df['Date'].dt.strftime('%B')
                    pbi_df['Quarter'] = pbi_df['Date'].dt.quarter
                
                csv = pbi_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📊 Download Power BI CSV",
                    data=csv,
                    file_name=f"powerbi_ready_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )

else:
    # No data loaded
    st.info("👈 Use the sidebar to load or generate data")
    
    st.markdown("""
    ### 🚀 Quick Start Guide
    
    1. **Generate Sample Data** - Click "Generate Sample Data" in the sidebar
    2. **Upload Your Data** - Upload CSV or Excel files
    3. **Auto-Clean** - Toggle auto-clean on/off
    
    ### 🔧 What This Dashboard Does
    
    - ✅ Detects and fixes missing values
    - ✅ Removes duplicate records
    - ✅ Standardizes text and dates
    - ✅ Copes with outliers
    - ✅ Generates visual summaries
    - ✅ Exports cleaned data
    """)

st.markdown("---")
st.caption("🧹 Data Cleaning Dashboard v2.0 • Built with Streamlit & Pandas")