# Import all required modules
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db, User, Subject, Attendance

admin = Blueprint('admin', __name__, url_prefix='/admin')

@admin.before_request
@login_required
def before_request():
    if not current_user.is_authenticated or current_user.role != 'admin':
        flash('Access denied.')
        return redirect(url_for('admin.dashboard'))

@admin.route('/dashboard')
@login_required
def dashboard():
    # Get statistics
    total_students = User.query.filter_by(role='student').count()
    active_students = User.query.filter_by(role='student', is_approved=True).count()
    total_subjects = Subject.query.count()
    pending_count = User.query.filter_by(role='student', is_approved=False).count()
    
    # Get all students
    students = User.query.filter_by(role='student').all()
    
    return render_template('admin/dashboard.html',
                         total_students=total_students,
                         active_students=active_students,
                         total_subjects=total_subjects,
                         pending_count=pending_count,
                         students=students)

@admin.route('/add_student', methods=['GET', 'POST'])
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

@admin.route('/manage_subjects', methods=['GET', 'POST'])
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

@admin.route('/delete_subject/<int:subject_id>')
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    db.session.delete(subject)
    db.session.commit()
    
    flash('Subject deleted successfully!')
    return redirect(url_for('admin.manage_subjects'))

@admin.route('/pending_approvals')
def pending_approvals():
    pending_students = User.query.filter_by(role='student', is_approved=False).all()
    return render_template('admin/pending_approvals.html', students=pending_students)

@admin.route('/approve_user/<int:user_id>')
def approve_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'student':
        user.is_approved = True
        db.session.commit()
        flash('Student approved successfully!')
    return redirect(url_for('admin.pending_approvals'))

@admin.route('/reject_user/<int:user_id>')
def reject_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'student':
        db.session.delete(user)
        db.session.commit()
        flash('Student rejected and removed from the system.')
    return redirect(url_for('admin.pending_approvals'))

@admin.route('/mark_attendance/<int:student_id>', methods=['POST'])
def mark_attendance(student_id):
    student = User.query.get_or_404(student_id)
    if student.role != 'student':
        flash('Invalid student ID.')
        return redirect(url_for('admin.dashboard'))
    
    date = request.form.get('date')
    subject_id = request.form.get('subject_id')
    status = request.form.get('status')
    
    attendance = Attendance(
        student_id=student_id,
        subject_id=subject_id,
        date=date,
        status=status
    )
    
    db.session.add(attendance)
    db.session.commit()
    
    flash('Attendance marked successfully!')
    return redirect(url_for('admin.dashboard'))
