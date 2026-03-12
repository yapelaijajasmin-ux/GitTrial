
import pandas as pd
from database import get_db_connection # <-- Updated import

def get_historical_cases():
    """
    Retrieves historical schedules from the database to serve as cases.
    """
    conn = get_db_connection() # <-- Use the centralized connection function
    if not conn:
        return []

    cases = []
    try:
        # Join with Subjects table to get subject details needed for similarity scoring
        query = """
            SELECT hs.*, s.credits, s.roomtyperequired 
            FROM HistoricalSchedules hs 
            JOIN Subjects s ON hs.subjectid = s.subjectid
        """
        df = pd.read_sql_query(query, conn)
        cases = df.to_dict('records')
    except Exception as e:
        print(f"An error occurred while fetching historical cases: {e}")
    finally:
        if conn:
            conn.close()
    
    return cases

def find_similar_case(new_offering, cases):
    """
    Finds the most similar past schedule (case) to a new offering.
    Similarity is based on subject credits and required room type.
    """
    best_case = None
    max_similarity = -1

    if not cases:
        print("No historical cases to compare against.")
        return None

    for case in cases:
        similarity = 0
        # More weight can be given to certain features if needed
        if case['credits'] == new_offering['credits']:
            similarity += 1
        if case['roomtyperequired'].lower() == new_offering['roomtyperequired'].lower():
            similarity += 1

        if similarity > max_similarity:
            max_similarity = similarity
            best_case = case
    
    return best_case

if __name__ == '__main__':
    historical_cases = get_historical_cases()
    
    if historical_cases:
        # Example: Find a past case for a new 3-credit lecture subject
        new_subject_offering = {'credits': 3, 'roomtyperequired': 'Lecture'}
        
        similar_schedule = find_similar_case(new_subject_offering, historical_cases)
        
        if similar_schedule:
            print("--- Case-Based Reasoning Test ---")
            print(f"For a new offering: {new_subject_offering}")
            print("Found a similar past schedule to use as a template:")
            print(similar_schedule)