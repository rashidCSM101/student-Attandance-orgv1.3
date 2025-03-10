from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import login_user, login_required, logout_user, current_user
from datetime import datetime
import os

# Import extensions
from extensions import db, login_manager
# Import models
from models import init_db

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///instance/database.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Initialize models
    with app.app_context():
        User, Subject, Attendance = init_db(db)

        @login_manager.user_loader
        def load_user(user_id):
            return User.query.get(int(user_id))

        # Import and register blueprints
        from admin.routes import admin_bp, init_models
        init_models(app)  # Initialize models in the blueprint
        app.register_blueprint(admin_bp)

        # Register routes
        @app.route('/')
        def index():
            return render_template('index.html')

        @app.route('/login', methods=['GET', 'POST'])
        def login():
            if request.method == 'POST':
                email = request.form.get('email')
                password = request.form.get('password')
                user = User.query.filter_by(email=email).first()
                
                if user and user.check_password(password):
                    if user.role == 'student' and not user.is_approved:
                        flash('Your account is pending approval. Please wait for admin approval.')
                        return redirect(url_for('login'))
                    
                    login_user(user)
                    
                    if user.role == 'admin':
                        return redirect(url_for('admin.dashboard'))
                    return redirect(url_for('dashboard'))
                    
                flash('Invalid email or password')
            return render_template('login.html')

        @app.route('/signup', methods=['GET', 'POST'])
        def signup():
            if request.method == 'POST':
                name = request.form.get('name')
                email = request.form.get('email')
                password = request.form.get('password')
                roll_number = request.form.get('roll_number')

                if User.query.filter_by(email=email).first():
                    flash('Email already registered.')
                    return redirect(url_for('signup'))
                
                if User.query.filter_by(roll_number=roll_number).first():
                    flash('Roll number already registered.')
                    return redirect(url_for('signup'))

                user = User(
                    name=name,
                    email=email,
                    roll_number=roll_number,
                    role='student',
                    is_approved=False
                )
                user.set_password(password)
                
                db.session.add(user)
                db.session.commit()
                
                flash('Registration successful! Please wait for admin approval before logging in.')
                return redirect(url_for('login'))
            
            return render_template('signup.html')

        @app.route('/logout')
        @login_required
        def logout():
            logout_user()
            return redirect(url_for('index'))

        @app.route('/dashboard')
        @login_required
        def dashboard():
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            
            if not current_user.is_approved:
                flash('Your account is pending approval. Please wait for admin approval.', 'warning')
                return redirect(url_for('index'))
            
            # Get all attendance records for the current user
            attendance_records = Attendance.query.filter_by(student_id=current_user.id).all()
            
            # Calculate total attendance stats
            total_classes = len(attendance_records)
            present_count = sum(1 for record in attendance_records if record.status == 'Present')
            absent_count = sum(1 for record in attendance_records if record.status == 'Absent')
            late_count = sum(1 for record in attendance_records if record.status == 'Late')
            
            attendance_percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
            
            # Get attendance by subject
            subjects = Subject.query.all()
            attendance_by_subject = {}
            
            for subject in subjects:
                subject_records = [r for r in attendance_records if r.subject_id == subject.id]
                total = len(subject_records)
                present = sum(1 for r in subject_records if r.status == 'Present')
                percentage = (present / total * 100) if total > 0 else 0
                
                attendance_by_subject[subject.name] = {
                    'total': total,
                    'present': present,
                    'percentage': percentage
                }
            
            return render_template('dashboard.html',
                                user=current_user,
                                total_classes=total_classes,
                                present_count=present_count,
                                absent_count=absent_count,
                                late_count=late_count,
                                attendance_percentage=attendance_percentage,
                                attendance_by_subject=attendance_by_subject)

        @app.route('/features')
        def features():
            return render_template('features.html')

        @app.route('/about')
        def about():
            return render_template('about.html')

        @app.route('/contact')
        def contact():
            return render_template('contact.html')

        @app.route('/check_attendance', methods=['GET', 'POST'])
        def check_attendance():
            if request.method == 'POST':
                roll_number = request.form.get('roll_number')
                cnic_number = request.form.get('cnic_number')
                
                # Find the student by roll number and CNIC
                student = User.query.filter_by(roll_number=roll_number, cnic_number=cnic_number).first()
                
                if not student:
                    flash('Invalid roll number or CNIC number. Please try again.', 'danger')
                    return redirect(url_for('check_attendance'))
                
                # Get all attendance records for the student
                attendance_records = Attendance.query.filter_by(student_id=student.id).all()
                
                # Calculate total attendance stats
                total_classes = len(attendance_records)
                present_count = sum(1 for record in attendance_records if record.status == 'Present')
                absent_count = sum(1 for record in attendance_records if record.status == 'Absent')
                late_count = sum(1 for record in attendance_records if record.status == 'Late')
                
                attendance_percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
                
                # Get attendance by subject
                subjects = Subject.query.all()
                attendance_by_subject = {}
                
                for subject in subjects:
                    subject_records = [r for r in attendance_records if r.subject_id == subject.id]
                    total = len(subject_records)
                    present = sum(1 for r in subject_records if r.status == 'Present')
                    percentage = (present / total * 100) if total > 0 else 0
                    
                    attendance_by_subject[subject.name] = {
                        'total': total,
                        'present': present,
                        'percentage': percentage
                    }
                
                return render_template('check_attendance_result.html',
                                    student=student,
                                    total_classes=total_classes,
                                    present_count=present_count,
                                    absent_count=absent_count,
                                    late_count=late_count,
                                    attendance_percentage=attendance_percentage,
                                    attendance_by_subject=attendance_by_subject)
            
            return render_template('check_attendance.html')

        @app.route('/profile')
        @login_required
        def profile():
            return render_template('profile.html', user=current_user)
            
        @app.route('/update_profile', methods=['POST'])
        @login_required
        def update_profile():
            if current_user.role != 'student':
                flash('Only students can update their profile.', 'warning')
                return redirect(url_for('profile'))
                
            # Update personal information
            current_user.name = request.form.get('name', current_user.name)
            current_user.email = request.form.get('email', current_user.email)
            current_user.phone = request.form.get('phone', current_user.phone)
            current_user.address = request.form.get('address', current_user.address)
            current_user.gender = request.form.get('gender', current_user.gender)
            current_user.cnic_number = request.form.get('cnic_number', current_user.cnic_number)
            
            # Update date of birth if provided
            dob_str = request.form.get('date_of_birth')
            if dob_str:
                try:
                    current_user.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
                except ValueError:
                    pass
            
            # Update educational information
            current_user.tenth_school = request.form.get('tenth_school', current_user.tenth_school)
            current_user.twelfth_school = request.form.get('twelfth_school', current_user.twelfth_school)
            current_user.department = request.form.get('department', current_user.department)
            
            # Handle percentage and year fields
            try:
                tenth_percentage = request.form.get('tenth_percentage')
                if tenth_percentage:
                    current_user.tenth_percentage = float(tenth_percentage)
                    
                tenth_year = request.form.get('tenth_year')
                if tenth_year:
                    current_user.tenth_year = int(tenth_year)
                    
                twelfth_percentage = request.form.get('twelfth_percentage')
                if twelfth_percentage:
                    current_user.twelfth_percentage = float(twelfth_percentage)
                    
                twelfth_year = request.form.get('twelfth_year')
                if twelfth_year:
                    current_user.twelfth_year = int(twelfth_year)
                    
                current_semester = request.form.get('current_semester')
                if current_semester:
                    current_user.current_semester = int(current_semester)
            except (ValueError, TypeError):
                flash('Please enter valid numeric values for percentages, years, and semester.', 'warning')
            
            # Handle profile picture upload
            if 'profile_pic' in request.files:
                profile_pic = request.files['profile_pic']
                if profile_pic.filename != '':
                    # Create uploads directory if it doesn't exist
                    upload_dir = os.path.join(app.static_folder, 'uploads')
                    if not os.path.exists(upload_dir):
                        os.makedirs(upload_dir)
                    
                    # Save the file with a secure filename
                    filename = f"profile_{current_user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"
                    file_path = os.path.join(upload_dir, filename)
                    profile_pic.save(file_path)
                    
                    # Update the user's profile_pic field with the relative path
                    current_user.profile_pic = f"uploads/{filename}"
            
            # Save changes to database
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))

        # Create database tables
        db.create_all()

        # Create admin user if not exists
        admin_user = User.query.filter_by(role='admin').first()
        if not admin_user:
            admin_user = User(
                email='admin@example.com',
                name='Admin',
                roll_number='ADMIN001',
                role='admin',
                is_approved=True
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created!")

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
