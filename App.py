from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db = SQLAlchemy(app)

# Models
class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    subject = db.Column(db.String(100))
    is_substitute = db.Column(db.Boolean, default=False)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer)
    date = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(10))  # 'present' or 'absent'

# Homepage
@app.route('/')
def home():
    return render_template('home.html')

# Admin Register/Login
@app.route('/admin/register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'POST':
        admin = Admin(username=request.form['username'], password=request.form['password'])
        db.session.add(admin)
        db.session.commit()
        return redirect('/admin/login')
    return render_template('admin_register.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        admin = Admin.query.filter_by(username=request.form['username'], password=request.form['password']).first()
        if admin:
            session['admin'] = admin.username
            return redirect('/admin/dashboard')
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin/login')
    return render_template('admin_dashboard.html')

# Student Register/Login
@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        student = Student(username=request.form['username'], password=request.form['password'])
        db.session.add(student)
        db.session.commit()
        return redirect('/student/login')
    return render_template('student_register.html')

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        student = Student.query.filter_by(username=request.form['username'], password=request.form['password']).first()
        if student:
            session['student'] = student.username
            return redirect('/student/dashboard')
    return render_template('student_login.html')

import random

def generate_daily_timetable():
    subjects = db.session.query(Teacher.subject).distinct().all()
    subject_list = [s[0] for s in subjects]
    timetable = []
    used_subjects = []
    period_counter = 1
    slot_order = [
        'Period 1', 'Period 2', 'Break 1',
        'Period 3', 'Period 4', 'Lunch',
        'Period 5', 'Period 6', 'Break 2',
        'Period 7', 'Period 8'
    ]

    for slot in slot_order:
        if 'Break' in slot:
            timetable.append({
                'slot': slot,
                'type': 'Short Break',
                'subject': '-',
                'teachers': ['10 min break']
            })
        elif 'Lunch' in slot:
            timetable.append({
                'slot': slot,
                'type': 'Lunch',
                'subject': '-',
                'teachers': ['Lunch - 45 min']
            })
        else:
            if not subject_list:
                subject_list = [s[0] for s in subjects]  # refill subject list if all used
            subject = subject_list.pop(0)
            used_subjects.append(subject)

            regulars = Teacher.query.filter_by(subject=subject, is_substitute=False).all()
            available_teachers = []

            for t in regulars:
                last_att = Attendance.query.filter_by(teacher_id=t.id).order_by(Attendance.date.desc()).first()
                if not last_att or last_att.status == 'present':
                    available_teachers.append(t)

            if not available_teachers:
                substitutes = Teacher.query.filter_by(subject=subject, is_substitute=True).all()
                available_teachers = substitutes

            assigned_teacher = random.choice(available_teachers) if available_teachers else None

            timetable.append({
                'slot': slot,
                'type': 'Class',
                'subject': subject,
                'teachers': [assigned_teacher.name] if assigned_teacher else ['No teacher available']
            })
            period_counter += 1

    return timetable



# Admin Timetable View
@app.route('/admin/timetable')
def generate_timetable():
    if 'admin' not in session:
        return redirect('/admin/login')
    timetable = generate_daily_timetable()
    return render_template('timetable.html', timetable=timetable)

# Student Dashboard View
@app.route('/student/dashboard')
def student_dashboard():
    if 'student' not in session:
        return redirect('/student/login')
    timetable = generate_daily_timetable()
    return render_template('student_dashboard.html', timetable=timetable)

# Add Teacher
@app.route('/admin/add_teacher', methods=['GET', 'POST'])
def add_teacher():
    if request.method == 'POST':
        teacher = Teacher(
            name=request.form['name'],
            subject=request.form['subject'],
            is_substitute=('is_substitute' in request.form)
        )
        db.session.add(teacher)
        db.session.commit()
        return redirect('/admin/dashboard')
    return render_template('add_teacher.html')

@app.route('/admin/attendance', methods=['GET', 'POST'])
def mark_attendance():
    teachers = Teacher.query.all()
    if request.method == 'POST':
        today = datetime.utcnow().date()

        # Optional: delete previous attendance for the day
        Attendance.query.filter_by(date=today).delete()

        for teacher in teachers:
            status = request.form.get(str(teacher.id))
            record = Attendance(teacher_id=teacher.id, status=status, date=today)
            db.session.add(record)

        db.session.commit()
        return redirect('/admin/timetable')  # 👈 redirect to generate updated timetable

    return render_template('mark_attendance.html', teachers=teachers)

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
