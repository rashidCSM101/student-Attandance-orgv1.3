from app import db, User

def upgrade():
    # Add is_approved column
    with db.engine.connect() as conn:
        conn.execute('ALTER TABLE user ADD COLUMN is_approved BOOLEAN DEFAULT FALSE')
        
        # Set existing admin users as approved
        conn.execute("UPDATE user SET is_approved = TRUE WHERE role = 'admin'")
        
        # Set existing teacher users as approved
        conn.execute("UPDATE user SET is_approved = TRUE WHERE role = 'teacher'")
        
        # Set existing student users as approved (you may want to review this)
        conn.execute("UPDATE user SET is_approved = TRUE WHERE role = 'student'")

def downgrade():
    # Remove is_approved column
    with db.engine.connect() as conn:
        conn.execute('ALTER TABLE user DROP COLUMN is_approved')
