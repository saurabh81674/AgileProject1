from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2

app = Flask(__name__)
app.secret_key = "vp_college_attendance_key"

# Database connection function
def get_db_connection():
    return psycopg2.connect(
        host="localhost", 
        database="Project", 
        user="postgres", 
        password="181905"
    )

# Helper function to determine which table to use based on class
def get_table_name(class_name):
    if "SY" in class_name.upper():
        return "attendance_sy"
    return "attendance_ty"

# --- MAIN ROUTES ---

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/login')
def login():
    return render_template('index.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- TEACHER AUTHENTICATION & SAVING ---

@app.route('/save_teacher', methods=['POST'])
def save_teacher():
    name = request.form['teacher_name']
    dept = request.form['department']
    email = request.form['email']
    password = request.form['password']
    
    # Get all checked subjects and join them into a single comma-separated string
    subjects_list = request.form.getlist('subjects')
    subjects_string = ", ".join(subjects_list)

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO teachers (teacher_name, department, email, password, subject) VALUES (%s, %s, %s, %s, %s)",
                (name, dept, email, password, subjects_string))
    conn.commit()
    cur.close()
    conn.close()
    return "Teacher Saved Successfully! <a href='/'>Go Back</a>"

@app.route('/auth_teacher', methods=['POST'])
def auth_teacher():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, teacher_name, subject FROM teachers WHERE email = %s AND password = %s", 
                (request.form['email'], request.form['password']))
    user = cur.fetchone()
    cur.close()
    conn.close()
    
    if user:
        session['role'] = 'teacher'
        session['user_id'] = user[0]
        session['name'] = user[1]
        
        # Split the comma-separated string back into a Python list for the dropdown
        subjects_string = user[2] if user[2] else ""
        session['subjects'] = [s.strip() for s in subjects_string.split(',') if s.strip()]
        
        return redirect(url_for('teacher_dashboard'))
    return "Invalid Teacher Credentials. <a href='/login'>Try Again</a>"

# --- STUDENT AUTHENTICATION & DASHBOARD ---

@app.route('/save_student', methods=['POST'])
def save_student():
    name = request.form['student_name']
    roll = request.form['roll_number']
    s_class = request.form['class_name']
    dept = request.form['department']
    year = request.form['year'] # Capturing year which was previously omitted
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cur = conn.cursor()
    # Insert into pending_students instead of students
    cur.execute("INSERT INTO pending_students (student_name, roll_number, class_name, department, year, email, password) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (name, roll, s_class, dept, year, email, password))
    conn.commit()
    cur.close()
    conn.close()
    return "Registration submitted! Pending teacher approval. <a href='/'>Go Back</a>"

@app.route('/auth_student', methods=['POST'])
def auth_student():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, student_name, roll_number, class_name FROM students WHERE email = %s AND password = %s", 
                (request.form['email'], request.form['password']))
    user = cur.fetchone()
    cur.close()
    conn.close()
    
    if user:
        session['role'] = 'student'
        session['user_id'] = user[0]
        session['name'] = user[1]
        session['roll_number'] = user[2]
        session['class_name'] = user[3]
        return redirect(url_for('student_dashboard'))
    return "Invalid Student Credentials. <a href='/login'>Try Again</a>"

@app.route('/student_dashboard')
def student_dashboard():
    if 'role' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    s_id = session['user_id']
    cls = session['class_name']
    table = get_table_name(cls)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT attendance_date, subject, status FROM {table} WHERE student_id = %s ORDER BY attendance_date DESC", (s_id,))
    records = cur.fetchall()
    cur.close()
    conn.close()
    
    total_lectures = len(records)
    present_count = sum(1 for r in records if r[2] == 'Present')
    percentage = round((present_count / total_lectures * 100)) if total_lectures > 0 else 0
    subjects = list(set(r[1] for r in records))
    
    return render_template('student_dashboard.html', 
                           name=session['name'], roll=session['roll_number'], cls=cls, 
                           records=records, total=total_lectures, present=present_count, 
                           percentage=percentage, subjects=subjects)

# --- ADMIN SETUP ---

@app.route('/create_admin', methods=['POST'])
def create_admin():
    name = request.form['admin_name']
    email = request.form['email']
    pwd = request.form['password']

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO admins (admin_name, email, password) VALUES (%s, %s, %s)", (name, email, pwd))
    conn.commit()
    cur.close()
    conn.close()
    return "Admin Created! <a href='/'>Go Back</a>"

# --- ADMIN AUTHENTICATION ---
@app.route('/auth_admin', methods=['POST'])
def auth_admin():
    conn = get_db_connection()
    cur = conn.cursor()
    # Using 'email' and 'password' as per your Admin form
    cur.execute("SELECT id, admin_name FROM admins WHERE email = %s AND password = %s", 
                (request.form['email'], request.form['password']))
    user = cur.fetchone()
    cur.close()
    conn.close()
    
    if user:
        session['role'] = 'admin'
        session['user_id'] = user[0]
        session['name'] = user[1]
        return redirect(url_for('admin_dashboard'))
    return "Invalid Admin Credentials. <a href='/login'>Try Again</a>"

# --- ADMIN DASHBOARD ---
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 1. Fetch All Teachers
    cur.execute("SELECT id, teacher_name, department, subject FROM teachers ORDER BY teacher_name")
    teachers = cur.fetchall()
    
    # 2. Fetch All Students
    cur.execute("SELECT id, student_name, roll_number, class_name, department FROM students ORDER BY class_name, roll_number")
    students = cur.fetchall()
    
    # 3. Fetch Attendance Summary for SY
    cur.execute("SELECT COUNT(*) FROM attendance_sy")
    sy_total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM attendance_sy WHERE status='Present'")
    sy_present = cur.fetchone()[0]
    sy_percent = round((sy_present / sy_total * 100)) if sy_total > 0 else 0
    
    # 4. Fetch Attendance Summary for TY
    cur.execute("SELECT COUNT(*) FROM attendance_ty")
    ty_total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM attendance_ty WHERE status='Present'")
    ty_present = cur.fetchone()[0]
    ty_percent = round((ty_present / ty_total * 100)) if ty_total > 0 else 0
    
    cur.close()
    conn.close()
    
    return render_template('admin_dashboard.html', 
                           name=session['name'],
                           teachers=teachers,
                           students=students,
                           sy_stats={'total': sy_total, 'percent': sy_percent},
                           ty_stats={'total': ty_total, 'percent': ty_percent})

# --- TEACHER DASHBOARD & ATTENDANCE LOGIC ---

@app.route('/teacher_dashboard')
def teacher_dashboard():
    if 'role' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cur = conn.cursor()
    # Fetch all pending students
    cur.execute("SELECT id, student_name, roll_number, class_name, email FROM pending_students ORDER BY id DESC")
    pending_students = cur.fetchall()
    cur.close()
    conn.close()
    
    return render_template('teacher_dashboard.html', 
                           name=session['name'], 
                           subjects=session['subjects'],
                           pending_students=pending_students)
    


@app.route('/process_student_approval', methods=['POST'])
def process_student_approval():
    if 'role' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    pending_id = request.form['pending_id']
    action = request.form['action'] # Will be either 'Approve' or 'Reject'
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    if action == 'Approve':
        # Fetch the student's full data from the pending table
        cur.execute("SELECT student_name, roll_number, class_name, department, year, email, password FROM pending_students WHERE id = %s", (pending_id,))
        student = cur.fetchone()
        
        if student:
            # Insert into the main active students table
            cur.execute("INSERT INTO students (student_name, roll_number, class_name, department, year, email, password) VALUES (%s, %s, %s, %s, %s, %s, %s)", student)
            
    # Delete the record from the pending table regardless of approval or rejection
    cur.execute("DELETE FROM pending_students WHERE id = %s", (pending_id,))
    
    conn.commit()
    cur.close()
    conn.close()
    
    return redirect(url_for('teacher_dashboard'))



@app.route('/check_attendance', methods=['POST'])
def check_attendance():
    cls = request.form['class_name']
    dt = request.form['attendance_date']
    sub = request.form['subject']
    table = get_table_name(cls)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {table} WHERE attendance_date=%s AND subject=%s", (dt, sub))
    exists = cur.fetchone()[0] > 0
    cur.close()
    conn.close()
    
    return render_template('attendance_status.html', exists=exists, class_name=cls, date=dt, subject=sub)

@app.route('/view_day_attendance', methods=['GET'])
def view_day_attendance():
    cls = request.args.get('class_name')
    dt = request.args.get('date')
    sub = request.args.get('subject')
    table = get_table_name(cls)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"SELECT roll_number, student_name, status FROM {table} WHERE attendance_date=%s AND subject=%s ORDER BY roll_number", (dt, sub))
    records = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('view_day_attendance.html', records=records, class_name=cls, date=dt, subject=sub)

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    cls = request.form['class_name']
    dt = request.form['attendance_date']
    sub = request.form['subject']
    table = get_table_name(cls)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, student_name, roll_number FROM students WHERE class_name = %s ORDER BY roll_number", (cls,))
    all_students = cur.fetchall()
    
    cur.execute(f"SELECT student_id FROM {table} WHERE attendance_date=%s AND status='Absent' AND subject=%s", (dt, sub))
    absent_list = [row[0] for row in cur.fetchall()]
    
    cur.close()
    conn.close()
    return render_template('mark_attendance.html', students=all_students, absent_list=absent_list, class_name=cls, date=dt, subject=sub)

@app.route('/submit_attendance', methods=['POST'])
def submit_attendance():
    cls = request.form['class_name']
    dt = request.form['attendance_date']
    sub = request.form['subject']
    table = get_table_name(cls)
    absent_ids = request.form.getlist('absent_ids')
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM {table} WHERE attendance_date=%s AND subject=%s", (dt, sub))
    cur.execute("SELECT id, student_name, roll_number FROM students WHERE class_name = %s", (cls,))
    all_students = cur.fetchall()
    
    for s_id, s_name, s_roll in all_students:
        status = 'Absent' if str(s_id) in absent_ids else 'Present'
        cur.execute(f"INSERT INTO {table} (student_id, roll_number, student_name, subject, attendance_date, status) VALUES (%s, %s, %s, %s, %s, %s)", 
                    (s_id, s_roll, s_name, sub, dt, status))
    
    conn.commit()
    cur.close()
    conn.close()
    return "<h1>Attendance Updated Successfully!</h1><a href='/teacher_dashboard'>Back to Dashboard</a>"

from datetime import datetime

from datetime import datetime

from datetime import datetime
import json

@app.route('/generate_report', methods=['POST'])
def generate_report():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
        
    report_type = request.form.get('report_type')
    now = datetime.now()
    current_date = now.strftime("%d/%m/%Y")
    current_time = now.strftime("%I:%M %p").lower()
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    report_title = ""
    report_data = []
    summary = {'total_students': 0, 'avg_attendance': 0, 'defaulters': 0, 'safe_students': 0}
    
    # Chart Controls
    show_pie = False
    show_bar = False
    chart_labels = []
    chart_values = []
    
    total_class_lectures = 0
    total_class_present = 0

    if report_type == '1':
        roll_no = request.form.get('roll_number')
        sub = request.form.get('subject')
        cur.execute("SELECT class_name, student_name FROM students WHERE roll_number=%s", (roll_no,))
        student = cur.fetchone()
        
        if student:
            cls_name, student_name = student[0], student[1]
            table = get_table_name(cls_name)
            report_title = f"Subject Attendance: {sub} ({cls_name})"
            
            cur.execute(f"SELECT COUNT(*), SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) FROM {table} WHERE roll_number=%s AND subject=%s", (roll_no, sub))
            data = cur.fetchone()
            total, present = data[0] or 0, data[1] or 0
            percent = round((present / total * 100)) if total > 0 else 0
            remark = "Safe" if percent >= 75 else "Defaulter"
            
            report_data.append({'roll': roll_no, 'name': student_name, 'cls': cls_name, 'total': total, 'present': present, 'percent': percent, 'remark': remark})
            summary['total_students'] = 1
            summary['avg_attendance'] = percent

    elif report_type == '2':
        roll_no = request.form.get('roll_number')
        cls_name = request.form.get('class_name')
        table = get_table_name(cls_name)
        report_title = f"Overall Attendance Report - {cls_name}"
        show_bar = True # Bar chart for subjects
        
        cur.execute("SELECT student_name FROM students WHERE roll_number=%s AND class_name=%s", (roll_no, cls_name))
        student = cur.fetchone()
        student_name = student[0] if student else "Unknown"
        
        cur.execute(f"SELECT subject, COUNT(*), SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) FROM {table} WHERE roll_number=%s GROUP BY subject", (roll_no,))
        for sub, total, present in cur.fetchall():
            percent = round((present / total * 100)) if total > 0 else 0
            remark = "Safe" if percent >= 75 else "Defaulter"
            report_data.append({'roll': roll_no, 'name': student_name, 'cls': sub, 'total': total, 'present': present, 'percent': percent, 'remark': remark})
            total_class_lectures += total
            total_class_present += present
            
            chart_labels.append(sub)
            chart_values.append(percent)
            
        summary['total_students'] = 1
        summary['avg_attendance'] = round((total_class_present / total_class_lectures * 100)) if total_class_lectures > 0 else 0

    elif report_type == '3':
        cls_name = request.form.get('class_name')
        sub = request.form.get('subject')
        table = get_table_name(cls_name)
        report_title = f"Class Attendance: {sub} ({cls_name})"
        show_pie = True # Pie chart for Safe vs Defaulters in this subject
        
        cur.execute(f"SELECT roll_number, student_name, COUNT(*), SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) FROM {table} WHERE subject=%s GROUP BY roll_number, student_name ORDER BY roll_number", (sub,))
        for roll, name, total, present in cur.fetchall():
            percent = round((present / total * 100)) if total > 0 else 0
            remark = "Safe" if percent >= 75 else "Defaulter"
            report_data.append({'roll': roll, 'name': name, 'cls': cls_name, 'total': total, 'present': present, 'percent': percent, 'remark': remark})
            total_class_lectures += total
            total_class_present += present
            
            if percent >= 75:
                summary['safe_students'] += 1
            else:
                summary['defaulters'] += 1
                
        summary['total_students'] = len(report_data)
        summary['avg_attendance'] = round((total_class_present / total_class_lectures * 100)) if total_class_lectures > 0 else 0

    elif report_type in ['4', '5']:
        cls_name = request.form.get('class_name')
        table = get_table_name(cls_name)
        
        if report_type == '4':
            report_title = f"Overall Class Attendance ({cls_name})"
            show_pie = True # Pie chart for Class Overall
        else:
            report_title = f"Defaulter List < 75% ({cls_name})"
            show_bar = True # Bar chart showing defaulters
            
        cur.execute(f"SELECT roll_number, student_name, COUNT(*), SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) FROM {table} GROUP BY roll_number, student_name ORDER BY roll_number")
        
        for roll, name, total, present in cur.fetchall():
            percent = round((present / total * 100)) if total > 0 else 0
            remark = "Safe" if percent >= 75 else "Defaulter"
            
            if percent >= 75:
                summary['safe_students'] += 1
            else:
                summary['defaulters'] += 1
            
            # Filter for Report 5
            if report_type == '5' and percent >= 75:
                continue
                
            report_data.append({'roll': roll, 'name': name, 'cls': cls_name, 'total': total, 'present': present, 'percent': percent, 'remark': remark})
            total_class_lectures += total
            total_class_present += present
            
            if report_type == '5':
                chart_labels.append(name.split()[0])
                chart_values.append(percent)
                
        summary['total_students'] = len(report_data) if report_type == '5' else summary['safe_students'] + summary['defaulters']
        summary['avg_attendance'] = round((total_class_present / total_class_lectures * 100)) if total_class_lectures > 0 else 0

    cur.close()
    conn.close()
    
    return render_template('report_view.html', 
                           report_title=report_title, 
                           current_date=current_date, 
                           current_time=current_time, 
                           report_data=report_data, 
                           summary=summary, 
                           show_pie=show_pie, 
                           show_bar=show_bar,
                           chart_labels=json.dumps(chart_labels), 
                           chart_values=json.dumps(chart_values))
    
    
    
if __name__ == "__main__":
    app.run(debug=True)