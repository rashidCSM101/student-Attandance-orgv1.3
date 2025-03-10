from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# Global model references
User = None
Subject = None
Attendance = None

def init_db(db):
    global User, Subject, Attendance
    
    if User is not None:
        return User, Subject, Attendance
        
    class User(UserMixin, db.Model):
        __table_args__ = {'extend_existing': True}
        id = db.Column(db.Integer, primary_key=True)
        email = db.Column(db.String(120), unique=True, nullable=False)
        password_hash = db.Column(db.String(128))
        name = db.Column(db.String(120), nullable=False)
        roll_number = db.Column(db.String(20), unique=True, nullable=False)
        role = db.Column(db.String(20), nullable=False, default='student')
        is_approved = db.Column(db.Boolean, default=False)
        cnic_number = db.Column(db.String(15), unique=True)
        profile_pic = db.Column(db.String(200))
        
        # Personal Information
        date_of_birth = db.Column(db.Date)
        phone = db.Column(db.String(20))
        address = db.Column(db.String(200))
        gender = db.Column(db.String(10))
        
        # Educational Background
        tenth_school = db.Column(db.String(120))
        tenth_percentage = db.Column(db.Float)
        tenth_year = db.Column(db.Integer)
        twelfth_school = db.Column(db.String(120))
        twelfth_percentage = db.Column(db.Float)
        twelfth_year = db.Column(db.Integer)
        current_semester = db.Column(db.Integer)
        department = db.Column(db.String(120))
        
        # Relationships
        attendances = db.relationship('Attendance', backref='student', lazy=True)

        def set_password(self, password):
            self.password_hash = generate_password_hash(password)

        def check_password(self, password):
            return check_password_hash(self.password_hash, password)

    class Subject(db.Model):
        __table_args__ = {'extend_existing': True}
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(100), nullable=False)
        code = db.Column(db.String(20), unique=True, nullable=False)
        attendances = db.relationship('Attendance', backref='subject', lazy=True)

    class Attendance(db.Model):
        __table_args__ = {'extend_existing': True}
        id = db.Column(db.Integer, primary_key=True)
        date = db.Column(db.Date, nullable=False)
        status = db.Column(db.String(20), nullable=False)  # Present, Absent, Late
        student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
        subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)

    # Store references
    globals()['User'] = User
    globals()['Subject'] = Subject
    globals()['Attendance'] = Attendance

    return User, Subject, Attendance
