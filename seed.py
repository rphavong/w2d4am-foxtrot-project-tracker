"""Load sample data: the Lesson 2 flask-server project.

Run after create_db.py:  python seed.py
Safe to run more than once; it skips anything that already exists.
"""
from app import create_app
from models import Project, ProjectTool, Tool, ToolConnection, db

TOOLS = [
    ("Python", "language", "The programming language the whole app is written in."),
    ("Flask", "framework", "A small Python web framework: maps URLs (routes) to Python functions and returns responses."),
    ("Flask-SQLAlchemy", "library", "An ORM for Flask: lets you work with database tables as Python classes (models) instead of writing SQL."),
    ("psycopg", "driver", "The driver that lets Python send SQL to PostgreSQL."),
    ("PostgreSQL", "database", "A relational database that stores data in tables linked by keys."),
]

PROJECT = {
    "name": "Lesson 2 flask-server",
    "description": "Flask JSON API that reads student, class and grade data from a PostgreSQL 'students' database.",
    "repo_url": None,
}

WHY = {
    "Python": "Language for the server code and the models.",
    "Flask": "Defines the /students, /grades and name-search routes and returns JSON.",
    "Flask-SQLAlchemy": "Student, Class and Grade models; Student.query.all() instead of raw SQL.",
    "psycopg": "Used by SQLAlchemy under the hood (postgresql+psycopg:// URL) to reach PostgreSQL.",
    "PostgreSQL": "Stores the student, class and grade tables.",
}

CONNECTIONS = [
    ("Flask", "Flask-SQLAlchemy", "Flask routes query the database through SQLAlchemy models"),
    ("Flask-SQLAlchemy", "psycopg", "SQLAlchemy turns model queries into SQL and hands it to psycopg"),
    ("psycopg", "PostgreSQL", "psycopg sends the SQL to PostgreSQL and returns the rows"),
    ("Python", "Flask", "Flask is a Python library; the app is a Python program"),
]

app = create_app()

with app.app_context():
    tools = {}
    for name, category, description in TOOLS:
        tool = Tool.query.filter_by(name=name).first()
        if not tool:
            tool = Tool(name=name, category=category, description=description)
            db.session.add(tool)
        tools[name] = tool
    db.session.flush()  # gives new tools their ids

    project = Project.query.filter_by(name=PROJECT["name"]).first()
    if project:
        print(f"'{project.name}' already exists (id {project.id}); nothing to do.")
    else:
        project = Project(**PROJECT)
        db.session.add(project)
        db.session.flush()

        for name, why in WHY.items():
            db.session.add(ProjectTool(project_id=project.id, tool_id=tools[name].id, why=why))

        for source, target, label in CONNECTIONS:
            db.session.add(ToolConnection(
                project_id=project.id,
                source_tool_id=tools[source].id,
                target_tool_id=tools[target].id,
                label=label,
            ))
        print(f"Seeded '{project.name}' (id {project.id}) with {len(WHY)} tools and {len(CONNECTIONS)} connections.")

    db.session.commit()
