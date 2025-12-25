from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import init_db
from datetime import datetime
import os
from werkzeug.utils import secure_filename

# Create Blueprint
teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

# Get models (will be initialized when app context is available)
User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject = None, None, None, None, None, None

def init_models(app):
    global User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject
    User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject = init_db(db)

@teacher_bp.before_request
@login_required
def before_request():
    if not current_user.is_authenticated or current_user.role != 'teacher':
        flash('Access denied. You must be a teacher to access this page.')
        return redirect(url_for('index'))
    
    if not current_user.is_approved:
        flash('Your account is pending approval. Please wait for admin approval.')
        return redirect(url_for('index'))

@teacher_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # Update teacher profile information
        current_user.name = request.form.get('name')
        current_user.phone = request.form.get('phone')
        current_user.address = request.form.get('address')
        current_user.department = request.form.get('department')
        current_user.qualification = request.form.get('qualification')
        current_user.experience = request.form.get('experience')
        current_user.specialization = request.form.get('specialization')
        current_user.bio = request.form.get('bio')
        
        # Handle profile picture upload
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                # Create uploads directory if it doesn't exist
                upload_folder = os.path.join(current_app.static_folder, 'uploads')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                current_user.profile_pic = f'/static/uploads/{filename}'
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('teacher.profile'))
    
    return render_template('teacher/profile.html')

@teacher_bp.route('/mark_attendance/<int:subject_id>', methods=['GET', 'POST'])
@login_required
def mark_attendance(subject_id):
    # Check if the teacher is assigned to this subject
    teacher_subject = TeacherSubject.query.filter_by(
        teacher_id=current_user.id,
        subject_id=subject_id
    ).first()
    
    if not teacher_subject:
        flash('You are not assigned to this subject.', 'danger')
        return redirect(url_for('dashboard'))
    
    subject = Subject.query.get_or_404(subject_id)
    
    # Get only students who are registered for this subject
    registered_students = User.query.join(StudentSubject, User.id == StudentSubject.student_id)\
        .filter(StudentSubject.subject_id == subject_id)\
        .filter(User.role == 'student', User.is_approved == True)\
        .all()
    
    if request.method == 'POST':
        date_str = request.form.get('date')
        attendance_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Check if attendance already exists for this date and subject
        existing_attendance = Attendance.query.filter_by(
            date=attendance_date,
            subject_id=subject_id
        ).first()
        
        if existing_attendance:
            flash(f'Attendance for {subject.name} on {date_str} has already been marked.', 'warning')
            return redirect(url_for('teacher.mark_attendance', subject_id=subject_id))
        
        # Process attendance for each registered student
        for student in registered_students:
            status = request.form.get(f'status_{student.id}')
            remarks = request.form.get(f'remarks_{student.id}', '')
            
            if status:
                attendance = Attendance(
                    date=attendance_date,
                    status=status,
                    student_id=student.id,
                    subject_id=subject_id,
                    marked_by=current_user.id,
                    remarks=remarks
                )
                db.session.add(attendance)
        
        db.session.commit()
        flash('Attendance marked successfully!', 'success')
        return redirect(url_for('teacher.view_attendance', subject_id=subject_id))
    
    today = datetime.now().date()
    return render_template('teacher/mark_attendance.html', 
                           subject=subject, 
                           students=registered_students, 
                           today=today)

@teacher_bp.route('/view_attendance/<int:subject_id>', methods=['GET'])
@login_required
def view_attendance(subject_id):
    # Check if the teacher is assigned to this subject
    teacher_subject = TeacherSubject.query.filter_by(
        teacher_id=current_user.id,
        subject_id=subject_id
    ).first()
    
    if not teacher_subject:
        flash('You are not assigned to this subject.', 'danger')
        return redirect(url_for('dashboard'))
    
    subject = Subject.query.get_or_404(subject_id)
    
    # Get all dates for which attendance was marked for this subject
    attendance_dates = db.session.query(Attendance.date)\
        .filter_by(subject_id=subject_id)\
        .distinct()\
        .order_by(Attendance.date.desc())\
        .all()
    
    attendance_dates = [date[0] for date in attendance_dates]
    
    # Get all students
    students = User.query.filter_by(role='student', is_approved=True).all()
    
    # Get attendance records for each student on each date
    attendance_records = {}
    for student in students:
        attendance_records[student.id] = {}
        for date in attendance_dates:
            attendance = Attendance.query.filter_by(
                student_id=student.id,
                subject_id=subject_id,
                date=date
            ).first()
            
            if attendance:
                attendance_records[student.id][date.strftime('%Y-%m-%d')] = attendance.status
            else:
                attendance_records[student.id][date.strftime('%Y-%m-%d')] = 'Not Marked'
    
    return render_template('teacher/view_attendance.html',
                           subject=subject,
                           students=students,
                           attendance_dates=attendance_dates,
                           attendance_records=attendance_records)

@teacher_bp.route('/edit_attendance/<int:subject_id>/<string:date>', methods=['GET', 'POST'])
@login_required
def edit_attendance(subject_id, date):
    # Check if the teacher is assigned to this subject
    teacher_subject = TeacherSubject.query.filter_by(
        teacher_id=current_user.id,
        subject_id=subject_id
    ).first()
    
    if not teacher_subject:
        flash('You are not assigned to this subject.', 'danger')
        return redirect(url_for('dashboard'))
    
    subject = Subject.query.get_or_404(subject_id)
    attendance_date = datetime.strptime(date, '%Y-%m-%d').date()
    
    students = User.query.filter_by(role='student', is_approved=True).all()
    
    if request.method == 'POST':
        # Update attendance for each student
        for student in students:
            status = request.form.get(f'status_{student.id}')
            if status:
                # Check if attendance record exists
                attendance = Attendance.query.filter_by(
                    student_id=student.id,
                    subject_id=subject_id,
                    date=attendance_date
                ).first()
                
                if attendance:
                    attendance.status = status
                else:
                    attendance = Attendance(
                        date=attendance_date,
                        status=status,
                        student_id=student.id,
                        subject_id=subject_id,
                        marked_by=current_user.id
                    )
                    db.session.add(attendance)
        
        db.session.commit()
        flash('Attendance updated successfully!', 'success')
        return redirect(url_for('teacher.view_attendance', subject_id=subject_id))
    
    # Get existing attendance records
    attendance_records = {}
    for student in students:
        attendance = Attendance.query.filter_by(
            student_id=student.id,
            subject_id=subject_id,
            date=attendance_date
        ).first()
        
        if attendance:
            attendance_records[student.id] = attendance.status
        else:
            attendance_records[student.id] = 'Not Marked'
    
    return render_template('teacher/edit_attendance.html',
                           subject=subject,
                           students=students,
                           date=date,
                           attendance_records=attendance_records)

@teacher_bp.route('/dashboard')
@login_required
def dashboard():
    # Get subjects assigned to the teacher
    teacher_subjects = TeacherSubject.query.filter_by(teacher_id=current_user.id).all()
    subjects = []
    for ts in teacher_subjects:
        subject = Subject.query.get(ts.subject_id)
        if subject:
            subjects.append(subject)
    
    # Calculate statistics
    today = datetime.now().date()
    today_attendance_count = 0
    total_students = User.query.filter_by(role='student', is_approved=True).count()
    present_count = 0
    total_attendance_records = 0
    
    # Get recent attendance records
    recent_attendance = []
    
    for subject in subjects:
        # Count today's attendance for this subject
        today_records = Attendance.query.filter(
            Attendance.subject_id == subject.id,
            Attendance.date == today
        ).all()
        today_attendance_count += len(today_records)
        
        # Get the last 5 attendance dates for this subject
        attendance_dates = db.session.query(Attendance.date)\
            .filter(Attendance.subject_id == subject.id)\
            .group_by(Attendance.date)\
            .order_by(Attendance.date.desc())\
            .limit(5)\
            .all()
        
        for date_record in attendance_dates:
            date = date_record[0]
            
            # Count present students for this date and subject
            present_students = Attendance.query.filter(
                Attendance.subject_id == subject.id,
                Attendance.date == date,
                Attendance.status == 'present'
            ).count()
            
            # Count absent students for this date and subject
            absent_students = Attendance.query.filter(
                Attendance.subject_id == subject.id,
                Attendance.date == date,
                Attendance.status == 'absent'
            ).count()
            
            # Add to recent attendance records
            recent_attendance.append({
                'date': date,
                'subject_id': subject.id,
                'subject_name': subject.name,
                'present_count': present_students,
                'absent_count': absent_students
            })
            
            # Update total statistics
            present_count += present_students
            total_attendance_records += present_students + absent_students
    
    # Calculate present percentage
    present_percentage = 0
    if total_attendance_records > 0:
        present_percentage = round((present_count / total_attendance_records) * 100)
    
    # Sort recent attendance by date (newest first)
    recent_attendance = sorted(recent_attendance, key=lambda x: x['date'], reverse=True)[:5]
    
    return render_template('teacher/dashboard.html', 
                          subjects=subjects,
                          today_attendance_count=today_attendance_count,
                          total_students=total_students,
                          present_percentage=present_percentage,
                          recent_attendance=recent_attendance)
