"""
Phase 2 Data Loader - Load Model 3 (Customers) and Model 4 (Transactions)
Establishes proper foreign key relationships with existing conversions table
"""

import sqlite3
import csv
from pathlib import Path

DB_PATH = 'data/app.db'

def create_tables():
    """Create customers and transactions tables with foreign key constraints"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create customers table (Model 3)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            customer_id TEXT PRIMARY KEY,
            r_score REAL,
            m_score REAL,
            aov REAL,
            order_gap REAL,
            income_group TEXT,
            geo_location_cluster TEXT,
            ltv_score REAL,
            age_group TEXT
        )
    ''')
    
    # Create transactions table (Model 4)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            order_id TEXT PRIMARY KEY,
            sku_id TEXT,
            l0_industry TEXT,
            l1_sector TEXT,
            l2_category TEXT,
            l3_subcategory TEXT,
            l4_product TEXT,
            unit_purchased INTEGER,
            total_amount REAL,
            discount_amount REAL,
            net_amount REAL,
            shipping_fee REAL,
            tax_amount REAL,
            FOREIGN KEY (order_id) REFERENCES conversions(order_id)
        )
    ''')
    
    # Create indexes for fast lookups
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_ltv ON customers(ltv_score DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_income ON customers(income_group)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_geo ON customers(geo_location_cluster)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_order ON transactions(order_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(l2_category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_product ON transactions(l4_product)')
    
    conn.commit()
    conn.close()
    print("✓ Created customers and transactions tables with indexes")

def load_customers():
    """Load Model 3 - Customer Attribute Snapshot"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    csv_path = Path('model3_customer_attribute_snapshot.csv')
    if not csv_path.exists():
        print(f"✗ File not found: {csv_path}")
        return
    
    batch = []
    batch_size = 1000
    total = 0
    
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Parse R_Score - extract number from "5(Risk)" format
            r_score_str = row['R_Score'].split('(')[0] if row['R_Score'] else None
            r_score = float(r_score_str) if r_score_str else None
            
            batch.append((
                row['Customer_ID'],
                r_score,
                float(row['M_Score']) if row['M_Score'] else None,
                float(row['AOV']) if row['AOV'] else None,
                float(row['Order_gap']) if row['Order_gap'] else None,
                row['Income_group'],
                row['Geo_Location_Cluster'],
                float(row['LTV_Score']) if row['LTV_Score'] else None,
                row['Age_group']
            ))
            
            if len(batch) >= batch_size:
                cursor.executemany('''
                    INSERT OR REPLACE INTO customers 
                    (customer_id, r_score, m_score, aov, order_gap, income_group, 
                     geo_location_cluster, ltv_score, age_group)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', batch)
                total += len(batch)
                print(f"  Loaded {total} customers...", end='\r')
                batch = []
        
        # Insert remaining
        if batch:
            cursor.executemany('''
                INSERT OR REPLACE INTO customers 
                (customer_id, r_score, m_score, aov, order_gap, income_group, 
                 geo_location_cluster, ltv_score, age_group)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', batch)
            total += len(batch)
    
    conn.commit()
    conn.close()
    print(f"\n✓ Loaded {total} customers from Model 3")

def load_transactions():
    """Load Model 4 - Transactional Detail"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    csv_path = Path('model4_transactional_detail.csv')
    if not csv_path.exists():
        print(f"✗ File not found: {csv_path}")
        return
    
    batch = []
    batch_size = 1000
    total = 0
    
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            batch.append((
                row['Order_ID'],
                row['SKU_ID'],
                row['L0_Industry'],
                row['L1_Sector'],
                row['L2_Category'],
                row['L3_SubCategory'],
                row['L4_Product'],
                int(row['Unit_Purchased']) if row['Unit_Purchased'] else 0,
                float(row['Total_Amount']) if row['Total_Amount'] else 0.0,
                float(row['Discount_Amount']) if row['Discount_Amount'] else 0.0,
                float(row['Net_Amount']) if row['Net_Amount'] else 0.0,
                float(row['Shipping_Fee']) if row['Shipping_Fee'] else 0.0,
                float(row['Tax_Amount']) if row['Tax_Amount'] else 0.0
            ))
            
            if len(batch) >= batch_size:
                cursor.executemany('''
                    INSERT OR REPLACE INTO transactions 
                    (order_id, sku_id, l0_industry, l1_sector, l2_category, l3_subcategory, 
                     l4_product, unit_purchased, total_amount, discount_amount, net_amount, 
                     shipping_fee, tax_amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', batch)
                total += len(batch)
                print(f"  Loaded {total} transactions...", end='\r')
                batch = []
        
        # Insert remaining
        if batch:
            cursor.executemany('''
                INSERT OR REPLACE INTO transactions 
                (order_id, sku_id, l0_industry, l1_sector, l2_category, l3_subcategory, 
                 l4_product, unit_purchased, total_amount, discount_amount, net_amount, 
                 shipping_fee, tax_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', batch)
            total += len(batch)
    
    conn.commit()
    conn.close()
    print(f"\n✓ Loaded {total} transactions from Model 4")

def verify_data():
    """Verify loaded data and relationships"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check customer count
    cursor.execute('SELECT COUNT(*) FROM customers')
    customer_count = cursor.fetchone()[0]
    
    # Check transaction count
    cursor.execute('SELECT COUNT(*) FROM transactions')
    transaction_count = cursor.fetchone()[0]
    
    # Check linked conversions
    cursor.execute('''
        SELECT COUNT(DISTINCT c.customer_id) 
        FROM conversions c 
        INNER JOIN customers cu ON c.customer_id = cu.customer_id
    ''')
    linked_customers = cursor.fetchone()[0]
    
    cursor.execute('''
        SELECT COUNT(DISTINCT c.order_id) 
        FROM conversions c 
        INNER JOIN transactions t ON c.order_id = t.order_id
    ''')
    linked_transactions = cursor.fetchone()[0]
    
    conn.close()
    
    print("\n" + "="*60)
    print("DATA VERIFICATION:")
    print("="*60)
    print(f"Customers loaded:          {customer_count:,}")
    print(f"Transactions loaded:       {transaction_count:,}")
    print(f"Customers linked to campaigns: {linked_customers:,}")
    print(f"Transactions linked to campaigns: {linked_transactions:,}")
    print("="*60)

if __name__ == '__main__':
    print("Starting Phase 2 Data Load...")
    print("="*60)
    
    create_tables()
    load_customers()
    load_transactions()
    verify_data()
    
    print("\n✓ Phase 2 data load complete!")
