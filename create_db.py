"""Create the tables in the database named in DATABASE_URL.

Run once, after creating the database:  python create_db.py
(Plan non-goal: no migration tool; db.create_all() is enough for today.)
"""
from app import create_app
from models import db

app = create_app()

with app.app_context():
    db.create_all()
    print("Tables created: projects, tools, project_tools, tool_connections")
