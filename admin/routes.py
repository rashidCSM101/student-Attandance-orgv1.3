from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import init_db
from datetime import datetime

# Create Blueprint
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# Get models (will be initialized when app context is available)
User, Subject, Attendance = None, None, None

def init_models(app):
    global User, Subject, Attendance
    User, Subject, Attendance = init_db(db)

@admin_bp.before_request
@login_required
def before_request():
    if not current_user.is_authenticated or current_user.role != 'admin':
        flash('Access denied.')
        return redirect(url_for('admin.dashboard'))

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    # Get statistics
    total_students = User.query.filter_by(role='student').count()
    active_students = User.query.filter_by(role='student', is_approved=True).count()
    total_subjects = Subject.query.count()
    pending_count = User.query.filter_by(role='student', is_approved=False).count()
    
    # Get all students
    students = User.query.filter_by(role='student').all()
    
    # Get today's attendance
    today = datetime.now().date()
    todays_attendance = Attendance.query.filter_by(date=today).all()
    attendance_count = len(todays_attendance)
    present_count = sum(1 for a in todays_attendance if a.status == 'Present')
    
    return render_template('admin/dashboard.html',
                         total_students=total_students,
                         active_students=active_students,
                         total_subjects=total_subjects,
                         pending_count=pending_count,
                         students=students,
                         attendance_count=attendance_count,
                         present_count=present_count)

@admin_bp.route('/students/add', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        roll_number = request.form.get('roll_number')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.')
            return redirect(url_for('admin.add_student'))
            
        if User.query.filter_by(roll_number=roll_number).first():
            flash('Roll number already exists.')
            return redirect(url_for('admin.add_student'))
        
        user = User(
            name=name,
            email=email,
            roll_number=roll_number,
            role='student',
            is_approved=True
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Student added successfully!')
        return redirect(url_for('admin.dashboard'))
    
    return render_template('admin/add_student.html')

@admin_bp.route('/subjects/manage', methods=['GET', 'POST'])
@login_required
def manage_subjects():
    if request.method == 'POST':
        name = request.form.get('name')
        code = request.form.get('code')
        
        if Subject.query.filter_by(code=code).first():
            flash('Subject code already exists.')
            return redirect(url_for('admin.manage_subjects'))
        
        subject = Subject(name=name, code=code)
        db.session.add(subject)
        db.session.commit()
        
        flash('Subject added successfully!')
        return redirect(url_for('admin.manage_subjects'))
    
    subjects = Subject.query.all()
    return render_template('admin/manage_subjects.html', subjects=subjects)

@admin_bp.route('/subjects/delete/<int:subject_id>')
@login_required
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    
    # First, delete all attendance records associated with this subject
    Attendance.query.filter_by(subject_id=subject_id).delete()
    
    # Then delete the subject
    db.session.delete(subject)
    db.session.commit()
    
    flash('Subject deleted successfully!')
    return redirect(url_for('admin.manage_subjects'))

@admin_bp.route('/students/pending')
@login_required
def pending_approvals():
    pending_students = User.query.filter_by(role='student', is_approved=False).all()
    return render_template('admin/pending_approvals.html', students=pending_students)

@admin_bp.route('/students/approve/<int:user_id>')
@login_required
def approve_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'student':
        user.is_approved = True
        db.session.commit()
        flash('Student approved successfully!')
    return redirect(url_for('admin.pending_approvals'))

@admin_bp.route('/students/reject/<int:user_id>')
@login_required
def reject_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'student':
        db.session.delete(user)
        db.session.commit()
        flash('Student rejected and removed from the system.')
    return redirect(url_for('admin.pending_approvals'))

@admin_bp.route('/attendance/mark', methods=['GET'])
@login_required
def mark_attendance():
    students = User.query.filter_by(role='student', is_approved=True).order_by(User.roll_number).all()
    subjects = Subject.query.order_by(Subject.name).all()
    return render_template('admin/mark_attendance.html', students=students, subjects=subjects)

@admin_bp.route('/attendance/submit', methods=['POST'])
@login_required
def submit_attendance():
    date_str = request.form.get('date')
    subject_id = request.form.get('subject_id')
    
    try:
        # Convert date string to date object
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Check if attendance for this date and subject already exists
        existing_attendance = Attendance.query.filter_by(
            date=date,
            subject_id=subject_id
        ).first()
        
        if existing_attendance:
            flash('Attendance for this date and subject already exists!', 'error')
            return redirect(url_for('admin.mark_attendance'))
        
        # Get all students
        students = User.query.filter_by(role='student', is_approved=True).all()
        
        # Create attendance records for each student
        for student in students:
            status = request.form.get(f'attendance_{student.id}')
            if status:
                attendance = Attendance(
                    student_id=student.id,
                    subject_id=subject_id,
                    date=date,
                    status=status
                )
                db.session.add(attendance)
        
        db.session.commit()
        flash('Attendance marked successfully!', 'success')
        return redirect(url_for('admin.view_attendance', date=date_str))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error marking attendance: {str(e)}', 'error')
        return redirect(url_for('admin.mark_attendance'))

@admin_bp.route('/attendance/view')
@login_required
def view_attendance():
    date_str = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    subject_id = request.args.get('subject_id')
    
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        date = datetime.now().date()
    
    # Get all subjects and students
    subjects = Subject.query.order_by(Subject.name).all()
    students = User.query.filter_by(role='student', is_approved=True).all()
    
    # Calculate overall statistics for each student
    student_stats = {}
    for student in students:
        # Get all attendance records for this student
        records = Attendance.query.filter_by(student_id=student.id).all()
        total_classes = len(records)
        present_count = sum(1 for r in records if r.status == 'Present')
        absent_count = sum(1 for r in records if r.status == 'Absent')
        late_count = sum(1 for r in records if r.status == 'Late')
        
        attendance_percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
        
        student_stats[student.id] = {
            'student': student,
            'total_classes': total_classes,
            'present_count': present_count,
            'absent_count': absent_count,
            'late_count': late_count,
            'attendance_percentage': attendance_percentage
        }
    
    # Get daily attendance records
    daily_attendance = {}
    if date:
        # Filter by date and subject if specified
        query = Attendance.query.filter_by(date=date)
        if subject_id:
            query = query.filter_by(subject_id=subject_id)
        
        daily_records = query.all()
        for record in daily_records:
            subject_name = record.subject.name
            if subject_name not in daily_attendance:
                daily_attendance[subject_name] = {
                    'total': 0,
                    'present': 0,
                    'absent': 0,
                    'late': 0,
                    'records': []
                }
            
            stats = daily_attendance[subject_name]
            stats['total'] += 1
            stats[record.status.lower()] += 1
            stats['records'].append(record)
    
    return render_template(
        'admin/view_attendance.html',
        date=date,
        subjects=subjects,
        current_subject_id=subject_id,
        daily_attendance=daily_attendance,
        student_stats=student_stats
    )
