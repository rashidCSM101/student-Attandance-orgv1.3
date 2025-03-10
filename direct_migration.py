import sqlite3
import os

# Get the path to the database file
db_path = os.path.join('instance', 'database.db')

def column_exists(cursor, table, column):
    """Check if a column exists in a table"""
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [info[1] for info in cursor.fetchall()]
    return column in columns

def run_migration():
    # Connect to the SQLite database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("Checking and adding new columns to the user table...")
        
        # Columns to add with their types
        columns = {
            'cnic_number': 'VARCHAR(15)',
            'profile_pic': 'VARCHAR(200)',
            'date_of_birth': 'DATE',
            'phone': 'VARCHAR(20)',
            'address': 'VARCHAR(200)',
            'gender': 'VARCHAR(10)',
            'tenth_school': 'VARCHAR(120)',
            'tenth_percentage': 'FLOAT',
            'tenth_year': 'INTEGER',
            'twelfth_school': 'VARCHAR(120)',
            'twelfth_percentage': 'FLOAT',
            'twelfth_year': 'INTEGER',
            'current_semester': 'INTEGER',
            'department': 'VARCHAR(120)'
        }
        
        # Add each column if it doesn't exist
        for column, column_type in columns.items():
            if not column_exists(cursor, 'user', column):
                print(f"Adding column: {column}")
                cursor.execute(f'ALTER TABLE user ADD COLUMN {column} {column_type}')
            else:
                print(f"Column already exists: {column}")
        
        # Commit the changes
        conn.commit()
        print("Migration completed successfully!")
        
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        conn.rollback()
    finally:
        # Close the connection
        conn.close()

if __name__ == "__main__":
    run_migration()
