from app import db

def upgrade():
    # Add new columns to the user table
    with db.engine.connect() as conn:
        # Add CNIC number column
        conn.execute('ALTER TABLE user ADD COLUMN cnic_number VARCHAR(15) UNIQUE')
        
        # Add profile picture column
        conn.execute('ALTER TABLE user ADD COLUMN profile_pic VARCHAR(200)')
        
        # Add personal information columns
        conn.execute('ALTER TABLE user ADD COLUMN date_of_birth DATE')
        conn.execute('ALTER TABLE user ADD COLUMN phone VARCHAR(20)')
        conn.execute('ALTER TABLE user ADD COLUMN address VARCHAR(200)')
        conn.execute('ALTER TABLE user ADD COLUMN gender VARCHAR(10)')
        
        # Add educational background columns
        conn.execute('ALTER TABLE user ADD COLUMN tenth_school VARCHAR(120)')
        conn.execute('ALTER TABLE user ADD COLUMN tenth_percentage FLOAT')
        conn.execute('ALTER TABLE user ADD COLUMN tenth_year INTEGER')
        conn.execute('ALTER TABLE user ADD COLUMN twelfth_school VARCHAR(120)')
        conn.execute('ALTER TABLE user ADD COLUMN twelfth_percentage FLOAT')
        conn.execute('ALTER TABLE user ADD COLUMN twelfth_year INTEGER')
        conn.execute('ALTER TABLE user ADD COLUMN current_semester INTEGER')
        conn.execute('ALTER TABLE user ADD COLUMN department VARCHAR(120)')

def downgrade():
    # Remove added columns
    with db.engine.connect() as conn:
        # Remove educational background columns
        conn.execute('ALTER TABLE user DROP COLUMN department')
        conn.execute('ALTER TABLE user DROP COLUMN current_semester')
        conn.execute('ALTER TABLE user DROP COLUMN twelfth_year')
        conn.execute('ALTER TABLE user DROP COLUMN twelfth_percentage')
        conn.execute('ALTER TABLE user DROP COLUMN twelfth_school')
        conn.execute('ALTER TABLE user DROP COLUMN tenth_year')
        conn.execute('ALTER TABLE user DROP COLUMN tenth_percentage')
        conn.execute('ALTER TABLE user DROP COLUMN tenth_school')
        
        # Remove personal information columns
        conn.execute('ALTER TABLE user DROP COLUMN gender')
        conn.execute('ALTER TABLE user DROP COLUMN address')
        conn.execute('ALTER TABLE user DROP COLUMN phone')
        conn.execute('ALTER TABLE user DROP COLUMN date_of_birth')
        
        # Remove profile picture column
        conn.execute('ALTER TABLE user DROP COLUMN profile_pic')
        
        # Remove CNIC number column
        conn.execute('ALTER TABLE user DROP COLUMN cnic_number')
