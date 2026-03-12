import psycopg2
from psycopg2.extras import RealDictCursor

def get_db_connection():
    """Establishes connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="academic_scheduling_db",
            user="postgres",
            password="050105", 
            port="5432"
        )
        return conn
    except Exception as e:
        print(f"Error connecting to DB: {e}")
        return None

def fetch_all(query):
    """Executes a query and returns all results as a list of dictionaries."""
    conn = get_db_connection()
    if conn is None:
        return []
    
    try:
        # RealDictCursor allows you to access columns by name (e.g., row['firstname'])
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(query)
        data = cur.fetchall()
        cur.close()
        return data
    except Exception as e:
        print(f"Query Error: {e}")
        return []
    finally:
        conn.close()

        # ... (your existing get_db_connection and fetch_all functions above) ...

if __name__ == "__main__":
    print("--- Testing Database Connection ---")
    conn = get_db_connection()
    if conn:
        print("✅ Success: Connected to academic_scheduling_db!")
        
        # Test fetching instructors
        instructors = fetch_all("SELECT * FROM Instructor")
        print(f"✅ Found {len(instructors)} instructors in the database.")
        
        conn.close()
    else:
        print("❌ Error: Could not connect. Check if PostgreSQL is running and your password is correct.")