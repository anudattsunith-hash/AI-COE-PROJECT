"""
Load Models 1-2 data from CSV into SQLite database.
Run this once to populate the database with campaign and conversion data.
"""
import sqlite3
import csv
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "app.db")
MODEL1_PATH = os.path.join(os.path.dirname(__file__), "model1_campaign_definition.csv")
MODEL2_PATH = os.path.join(os.path.dirname(__file__), "model2_conversion_event_log.csv")


def create_tables(conn):
    """Create tables for Models 1 and 2"""
    cursor = conn.cursor()
    
    # Model 1: Campaign Definition
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campaigns_master (
            campaign_id TEXT PRIMARY KEY,
            experiment_id TEXT,
            test_variant_id TEXT,
            success_metric_target TEXT,
            success_metric_value REAL,
            campaign_focus_attribute TEXT,
            channel_type TEXT,
            start_date TEXT,
            end_date TEXT
        )
    """)
    
    # Model 2: Conversion Event Log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversions (
            order_id TEXT PRIMARY KEY,
            date TEXT,
            customer_id TEXT,
            campaign_id TEXT,
            test_variant_id TEXT,
            revenue REAL,
            cost REAL,
            purchase_channel TEXT,
            geo_target_id TEXT,
            FOREIGN KEY (campaign_id) REFERENCES campaigns_master(campaign_id)
        )
    """)
    
    # Create indexes for performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversions_campaign ON conversions(campaign_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversions_date ON conversions(date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_campaigns_dates ON campaigns_master(start_date, end_date)")
    
    conn.commit()
    print("✓ Tables created successfully")


def load_campaigns(conn):
    """Load Model 1 data"""
    cursor = conn.cursor()
    
    # Clear existing data
    cursor.execute("DELETE FROM campaigns_master")
    
    count = 0
    with open(MODEL1_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # success_metric_target is the metric NAME (CLV, Revenue, etc), success_metric_value is the number
            cursor.execute("""
                INSERT INTO campaigns_master 
                (campaign_id, experiment_id, test_variant_id, success_metric_target, 
                 success_metric_value, campaign_focus_attribute, channel_type, start_date, end_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row['Campaign_ID'],
                row['Experiment_ID'],
                row['test_variant_id'],
                row['success_metric_target'],  # This is text: CLV, Revenue, etc
                float(row['success_metric_value']),
                row['campaign_focus_attribute'],
                row['Channel_Type'],
                row['start_date'],
                row['end_date']
            ))
            count += 1
    
    conn.commit()
    print(f"✓ Loaded {count} campaigns")
    return count


def load_conversions(conn):
    """Load Model 2 data"""
    cursor = conn.cursor()
    
    # Clear existing data
    cursor.execute("DELETE FROM conversions")
    
    count = 0
    batch = []
    batch_size = 1000
    
    with open(MODEL2_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            batch.append((
                row['Order_ID'],
                row['Date'],
                row['Customer_ID'],
                row['Campaign_ID'],
                row['Test_Variant_ID'],
                float(row['Revenue']),
                float(row['Cost']),
                row['purchase_channel'],
                row['Geo_Target_ID']
            ))
            
            if len(batch) >= batch_size:
                cursor.executemany("""
                    INSERT INTO conversions 
                    (order_id, date, customer_id, campaign_id, test_variant_id, 
                     revenue, cost, purchase_channel, geo_target_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, batch)
                count += len(batch)
                batch = []
                if count % 50000 == 0:
                    print(f"  ... loaded {count} conversions")
    
    # Insert remaining
    if batch:
        cursor.executemany("""
            INSERT INTO conversions 
            (order_id, date, customer_id, campaign_id, test_variant_id, 
             revenue, cost, purchase_channel, geo_target_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, batch)
        count += len(batch)
    
    conn.commit()
    print(f"✓ Loaded {count} conversions")
    return count


def main():
    print("Loading data into SQLite...")
    print(f"Database: {DB_PATH}")
    
    # Ensure data directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    
    try:
        create_tables(conn)
        campaigns_count = load_campaigns(conn)
        conversions_count = load_conversions(conn)
        
        print("\n" + "="*50)
        print("✓ Data loading completed successfully!")
        print(f"  Campaigns: {campaigns_count}")
        print(f"  Conversions: {conversions_count}")
        print("="*50)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
