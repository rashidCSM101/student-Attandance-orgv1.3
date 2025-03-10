from app import app, db, User, Subject, Attendance
import os
from datetime import date, timedelta
import random

def init_db():
    # Create the database directory if it doesn't exist
    if not os.path.exists('instance'):
        os.makedirs('instance')
    
    # Create all tables
    with app.app_context():
        db.drop_all()
        db.create_all()
        
        print("Creating admin user...")
        # Create admin user
        admin = User(
            name='Admin',
            email='admin@example.com',
            roll_number='ADMIN001',
            role='admin',
            is_approved=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        
        print("Creating subjects...")
        # Create some sample subjects
        subjects = []
        subject_data = [
            ('Mathematics', 'MATH101'),
            ('Physics', 'PHY101'),
            ('Computer Science', 'CS101'),
            ('English', 'ENG101'),
            ('Chemistry', 'CHEM101')
        ]
        
        for name, code in subject_data:
            subject = Subject(name=name, code=code)
            db.session.add(subject)
            subjects.append(subject)
        db.session.commit()
        
        print("Creating test student...")
        # Create a test student
        student = User(
            name='Test Student',
            email='student@example.com',
            roll_number='STU001',
            role='student',
            is_approved=True
        )
        student.set_password('student123')
        db.session.add(student)
        db.session.commit()
        
        print("Adding sample attendance records...")
        # Add attendance for the last 30 days
        today = date.today()
        
        for subject in subjects:
            for i in range(30):
                day = today - timedelta(days=i)
                # Randomly mark some days as present, absent, or late
                status = random.choice(['Present', 'Present', 'Present', 'Absent', 'Late'])
                
                attendance = Attendance(
                    student_id=student.id,
                    subject_id=subject.id,
                    date=day,
                    status=status
                )
                db.session.add(attendance)
        
        db.session.commit()
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
