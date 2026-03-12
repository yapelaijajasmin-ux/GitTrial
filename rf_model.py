import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from database import get_db_connection

def train_rf_teacher_predictor():
    conn = get_db_connection()
    if not conn: return None, None
    
    # Updated query to match PostgreSQL lowercase columns
    df = pd.read_sql_query("SELECT subjectcode, employeenumber FROM HistoricalSchedules", conn)
    conn.close()

    if df.empty: return None, None

    le_sub = LabelEncoder()
    le_emp = LabelEncoder()

    df['sub_enc'] = le_sub.fit_transform(df['subjectcode'])
    df['emp_enc'] = le_emp.fit_transform(df['employeenumber'])

    model = RandomForestClassifier(n_estimators=100)
    model.fit(df[['sub_enc']], df['emp_enc'])
    
    return model, (le_sub, le_emp)

def predict_teacher(subject_code, model, encoders):
    if not model: return None
    le_sub, le_emp = encoders
    try:
        # Use lower() to match training data
        code_enc = le_sub.transform([subject_code.strip()])
        pred_enc = model.predict([code_enc])
        return le_emp.inverse_transform(pred_enc)[0]
    except:
        return None