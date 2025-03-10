from app import create_app, db
from migrations.add_profile_fields import upgrade

app = create_app()
with app.app_context():
    upgrade()
    print("Migration completed successfully!")
