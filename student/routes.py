from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import init_db
from datetime import datetime
import os
from werkzeug.utils import secure_filename

# Create Blueprint
student_bp = Blueprint('student', __name__, url_prefix='/student')

# Get models (will be initialized when app context is available)
User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject = None, None, None, None, None, None

def init_models(app):
    global User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject
    User, Subject, Attendance, TeacherSubject, Announcement, StudentSubject = init_db(db)

@student_bp.before_request
@login_required
def before_request():
    if not current_user.is_authenticated or current_user.role != 'student':
        flash('Access denied. You must be a student to access this page.')
        return redirect(url_for('index'))
    
    if not current_user.is_approved:
        flash('Your account is pending approval. Please wait for admin approval.')
        return redirect(url_for('index'))

@student_bp.route('/dashboard')
@login_required
def dashboard():
    # Get all attendance records for the student
    attendance_records = Attendance.query.filter_by(student_id=current_user.id).all()
    
    # Calculate overall attendance statistics
    total_classes = len(attendance_records)
    present_count = sum(1 for record in attendance_records if record.status == 'present')
    absent_count = sum(1 for record in attendance_records if record.status == 'absent')
    
    # Calculate overall percentage
    overall_percentage = 0
    if total_classes > 0:
        overall_percentage = round((present_count / total_classes) * 100)
    
    # Get subject-wise attendance
    subjects_attendance = []
    
    # Get all subjects
    subjects = Subject.query.all()
    
    for subject in subjects:
        # Get attendance records for this subject
        subject_records = Attendance.query.filter_by(
            student_id=current_user.id,
            subject_id=subject.id
        ).all()
        
        if subject_records:
            subject_total = len(subject_records)
            subject_present = sum(1 for record in subject_records if record.status == 'present')
            subject_absent = subject_total - subject_present
            
            subject_percentage = 0
            if subject_total > 0:
                subject_percentage = round((subject_present / subject_total) * 100)
            
            subjects_attendance.append({
                'name': subject.name,
                'code': subject.code,
                'present': subject_present,
                'absent': subject_absent,
                'percentage': subject_percentage
            })
    
    # Get recent attendance records (last 10)
    recent_attendance = []
    recent_records = Attendance.query.filter_by(student_id=current_user.id).order_by(Attendance.date.desc()).limit(10).all()
    
    for record in recent_records:
        subject = Subject.query.get(record.subject_id)
        if subject:
            recent_attendance.append({
                'date': record.date,
                'subject_name': subject.name,
                'status': record.status
            })
    
    # Get latest announcements for the base template
    latest_announcements = Announcement.query.order_by(Announcement.date_posted.desc()).limit(3).all()
    
    return render_template('student/dashboard.html',
                          total_classes=total_classes,
                          present_count=present_count,
                          absent_count=absent_count,
                          overall_percentage=overall_percentage,
                          subjects_attendance=subjects_attendance,
                          recent_attendance=recent_attendance,
                          latest_announcements=latest_announcements)

@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # Update student profile information
        current_user.name = request.form.get('name')
        current_user.phone = request.form.get('phone')
        current_user.address = request.form.get('address')
        current_user.department = request.form.get('department')
        
        # Handle profile picture upload
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                # Create uploads directory if it doesn't exist
                upload_folder = os.path.join(current_app.static_folder, 'uploads')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                # Create student directory if it doesn't exist
                student_folder = os.path.join(upload_folder, 'students')
                if not os.path.exists(student_folder):
                    os.makedirs(student_folder)
                
                # Save the file
                file_path = os.path.join(student_folder, filename)
                file.save(file_path)
                
                # Update the profile picture path in the database
                current_user.profile_pic = f'/static/uploads/students/{filename}'
        
        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('student.profile'))
    
    # Get latest announcements for the base template
    latest_announcements = Announcement.query.order_by(Announcement.date_posted.desc()).limit(3).all()
    
    return render_template('student/profile.html', 
                          user=current_user,
                          latest_announcements=latest_announcements)

@student_bp.route('/view_attendance')
@login_required
def view_attendance():
    # Get all subjects
    subjects = Subject.query.all()
    
    # Get attendance records for each subject
    subject_attendance = {}
    
    for subject in subjects:
        # Get attendance records for this subject
        records = Attendance.query.filter_by(
            student_id=current_user.id,
            subject_id=subject.id
        ).order_by(Attendance.date.desc()).all()
        
        if records:
            # For each record, get the teacher name who marked it
            for record in records:
                marker = User.query.get(record.marked_by)
                if marker:
                    record.marker_name = marker.name
                else:
                    record.marker_name = "Unknown"
            
            # Get teacher assigned to this subject
            teacher_subject = TeacherSubject.query.filter_by(subject_id=subject.id).first()
            teacher_name = "Not Assigned"
            if teacher_subject:
                teacher = User.query.get(teacher_subject.teacher_id)
                if teacher:
                    teacher_name = teacher.name
            
            subject_attendance[subject.id] = {
                'name': subject.name,
                'code': subject.code,
                'records': records,
                'teacher': teacher_name
            }
    
    # Get latest announcements for the base template
    latest_announcements = Announcement.query.order_by(Announcement.date_posted.desc()).limit(3).all()
    
    return render_template('student/view_attendance.html',
                          subject_attendance=subject_attendance,
                          latest_announcements=latest_announcements)

@student_bp.route('/subjects', methods=['GET', 'POST'])
@login_required
def manage_subjects():
    """View and register for subjects"""
    
    if request.method == 'POST':
        subject_id = request.form.get('subject_id')
        
        if not subject_id:
            flash('Subject selection is required.', 'danger')
            return redirect(url_for('student.manage_subjects'))
        
        # Check if already registered
        existing_enrollment = StudentSubject.query.filter_by(
            student_id=current_user.id, 
            subject_id=subject_id
        ).first()
        
        if existing_enrollment:
            flash('You are already registered for this subject.', 'info')
            return redirect(url_for('student.manage_subjects'))
        
        # Register for the subject
        new_enrollment = StudentSubject(
            student_id=current_user.id,
            subject_id=subject_id,
            registration_date=datetime.now()
        )
        
        try:
            db.session.add(new_enrollment)
            db.session.commit()
            flash('Successfully registered for the subject!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error registering for subject: {str(e)}', 'danger')
        
        return redirect(url_for('student.manage_subjects'))
    
    # Get all available subjects
    all_subjects = Subject.query.all()
    
    # Get subjects the student is already registered for
    enrolled_subjects = db.session.query(Subject).\
        join(StudentSubject, Subject.id == StudentSubject.subject_id).\
        filter(StudentSubject.student_id == current_user.id).all()
    
    # Subjects the student is not registered for
    available_subjects = [s for s in all_subjects if s not in enrolled_subjects]
    
    return render_template(
        'student/subjects.html',
        enrolled_subjects=enrolled_subjects,
        available_subjects=available_subjects
    )
