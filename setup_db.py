import sqlite3

def initialize_mock_database():
    """
    Function: initialize_mock_database
    Parameters: None
    Purpose: Creates a local SQLite database file named 'stocks.db', defines the 'stock_prices' schema, 
             and populates it with sample investment data for the agent to query.
    Calls: sqlite3.connect(), cursor.execute(), conn.commit()
    Called by: Script execution.
    """
    connection = sqlite3.connect("stocks.db")
    cursor = connection.cursor()

    # Create the table schema as requested in the problem statement
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_prices (
            company_name TEXT,
            closing_price REAL,
            date TEXT
        )
    """)

    # Clear existing data to prevent duplicates if run multiple times
    cursor.execute("DELETE FROM stock_prices")

    # Insert mock historical stock data
    sample_data = [
        ('Apple Inc.', 175.50, '2024-05-01'),
        ('Apple Inc.', 180.25, '2024-05-15'),
        ('Microsoft Corp.', 405.10, '2024-05-01'),
        ('Microsoft Corp.', 410.30, '2024-05-15'),
        ('Tesla Inc.', 185.00, '2024-05-01'),
        ('Tesla Inc.', 170.50, '2024-05-15')
    ]
    
    cursor.executemany(
        "INSERT INTO stock_prices (company_name, closing_price, date) VALUES (?, ?, ?)", 
        sample_data
    )
    
    connection.commit()
    connection.close()
    print("Database 'stocks.db' successfully created and populated with sample data.")

if __name__ == "__main__":
    initialize_mock_database()
