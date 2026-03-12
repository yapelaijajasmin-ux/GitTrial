from flask import Flask, render_template, Response, stream_with_context
import database
import rf_model
import csp_scheduler
import time
import json
import random

app = Flask(__name__)

@app.route('/')
def dashboard():
    stats = {
        'instructors': len(database.fetch_all("SELECT * FROM Instructor")),
        'subjects': len(database.fetch_all("SELECT * FROM Subject")),
        'rooms': len(database.fetch_all("SELECT * FROM Room")),
        'sections': len(database.fetch_all("SELECT * FROM Section"))
    }
    return render_template('dashboard.html', stats=stats)

@app.route('/instructors')
def view_instructors():
    data = database.fetch_all("SELECT * FROM Instructor")
    return render_template('list_view.html', title="Instructors", items=data)

@app.route('/subjects')
def view_subjects():
    data = database.fetch_all("SELECT * FROM Subject")
    return render_template('list_view.html', title="Subjects", items=data)

@app.route('/rooms')
def view_rooms():
    data = database.fetch_all("SELECT * FROM Room")
    return render_template('list_view.html', title="Rooms", items=data)

@app.route('/generate-stream')
def generate_stream():
    def generate():
        try:
            yield "data: 🚀 Starting AI Scheduling Pipeline...\n\n"
            
            # 1. Fetch Data
            subjects = database.fetch_all("SELECT * FROM Subject")
            rooms = database.fetch_all("SELECT * FROM Room")
            times = database.fetch_all("SELECT * FROM TimeSlot")
            instructors = database.fetch_all("SELECT * FROM Instructor")
            sections = database.fetch_all("""
                SELECT s.SectionID, s.YearLevel, c.CourseCode, c.CourseName 
                FROM Section s 
                JOIN Course c ON s.CourseCode = c.CourseCode
            """)

            # Train Model
            model, encoders = rf_model.train_rf_teacher_predictor()
            
            workload = []
            days_pool = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

            for sub in subjects:
                # Predict Teacher
                pred_emp = rf_model.predict_teacher(sub['subjectcode'], model, encoders) if model else instructors[0]['employeenumber']
                instructor_info = next((i for i in instructors if i['employeenumber'] == pred_emp), instructors[0])
                
                for sec in sections:
                    possible = []
                    # Filter rooms by type
                    valid_rooms = [r for r in rooms if r['roomtype'].lower() == sub['roomtyperequired'].lower()]
                    
                    for r in valid_rooms:
                        for t in times:
                            for day in days_pool:
                                possible.append({
                                    'emp_num': instructor_info['employeenumber'],
                                    'emp_name': f"{instructor_info['firstname']} {instructor_info['lastname']}",
                                    'room_id': r['roomid'],
                                    'room_name': r['roomname'],
                                    'building': r['buildingname'],
                                    'day': day,
                                    'time_id': t['timeid'],
                                    'start': t['starttime'].strftime('%I:%M %p'),
                                    'end': t['endtime'].strftime('%I:%M %p'),
                                    'course': sec['coursecode'],
                                    'year': sec['yearlevel']
                                })
                    
                    # --- SHUFFLE 1: Randomize the room/time options for THIS specific class ---
                    random.shuffle(possible)
                    
                    workload.append({
                        'id': f"{sub['subjectcode']}-{sec['sectionid']}",
                        'subject_name': sub['subjectname'],
                        'subject_code': sub['subjectcode'],
                        'PossibleAssignments': possible
                    })

            # --- SHUFFLE 2: Randomize which subject gets scheduled first ---
            random.shuffle(workload)

            yield f"data: 🧠 CSP Solver processing {len(workload)} assignments across 6 days...\n\n"
            
            # 3. Transform for CSP
            csp_workload = []
            for item in workload:
                # We store indices so we can retrieve the full dictionary later
                tuple_possible = [ (p['emp_num'], p['room_id'], p['day'], p['time_id'], workload.index(item), item['PossibleAssignments'].index(p)) for p in item['PossibleAssignments'] ]
                csp_workload.append({'id': item['id'], 'PossibleAssignments': tuple_possible})

            # Solve (Using a slice to keep speed high for the demo)
            solution = csp_scheduler.solve_csp(csp_workload[:25]) 

            if solution:
                yield "data: ✅ Success! Schedule Optimized.\n\n"
                final_results = []
                for var_id, val in solution.items():
                    workload_idx = val[4]
                    assignment_idx = val[5]
                    data = workload[workload_idx]['PossibleAssignments'][assignment_idx]
                    
                    row = {
                        'SubjectCode': workload[workload_idx]['subject_code'],
                        'SubjectName': workload[workload_idx]['subject_name'],
                        'Course': data['course'],
                        'Year': data['year'],
                        'Instructor': data['emp_name'],
                        'Room': data['room_name'],
                        'Building': data['building'],
                        'Day': data['day'],
                        'Time': f"{data['start']} - {data['end']}"
                    }
                    final_results.append(row)

                yield f"data: RESULT: {json.dumps(final_results)}\n\n"
            else:
                yield "data: ERROR: No conflict-free schedule found.\n\n"

        except Exception as e:
            yield f"data: ERROR: {str(e)}\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True)