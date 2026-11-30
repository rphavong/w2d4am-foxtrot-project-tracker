"""Database models (tables) for the Foxtrot Project Tracker.

Each class below maps to one PostgreSQL table, just like the Student / Class /
Grade models from Lesson 2.
"""
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

# The db object is created here without an app. app.py connects it to the
# Flask app with db.init_app(app). This lets tests use a separate database.
db = SQLAlchemy()


class Project(db.Model):
    """One project I built in the cohort (e.g. the Lesson 2 flask-server)."""

    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    repo_url = db.Column(db.String(255))
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # cascade="all, delete-orphan": deleting a project also deletes its
    # project_tools and tool_connections rows (plan, section 5).
    project_tools = db.relationship(
        "ProjectTool", backref="project", cascade="all, delete-orphan", lazy=True
    )
    connections = db.relationship(
        "ToolConnection", backref="project", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self, include_details=False):
        data = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "repo_url": self.repo_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_details:
            data["tools"] = [pt.to_dict() for pt in self.project_tools]
            data["connections"] = [c.to_dict() for c in self.connections]
        return data


class Tool(db.Model):
    """One tool, stored once and shared across projects (e.g. Flask)."""

    __tablename__ = "tools"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    category = db.Column(db.String(50))  # e.g. framework, database, driver
    description = db.Column(db.Text)  # what this tool IS

    project_tools = db.relationship("ProjectTool", backref="tool", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
        }


class ProjectTool(db.Model):
    """Join table: which tools a project used, and WHY it used each one."""

    __tablename__ = "project_tools"

    # Composite primary key: the same tool can't be attached to a project twice.
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    tool_id = db.Column(db.Integer, db.ForeignKey("tools.id"), primary_key=True)
    why = db.Column(db.Text)

    def to_dict(self):
        return {
            "tool_id": self.tool_id,
            "name": self.tool.name,
            "category": self.tool.category,
            "description": self.tool.description,
            "why": self.why,
        }


class ToolConnection(db.Model):
    """How two tools connect inside one project (a diagram edge)."""

    __tablename__ = "tool_connections"
    __table_args__ = (
        # Database-level guard: a tool can't connect to itself.
        db.CheckConstraint(
            "source_tool_id <> target_tool_id", name="ck_connection_not_self"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    source_tool_id = db.Column(db.Integer, db.ForeignKey("tools.id"), nullable=False)
    target_tool_id = db.Column(db.Integer, db.ForeignKey("tools.id"), nullable=False)
    label = db.Column(db.String(255))

    def to_dict(self):
        return {
            "id": self.id,
            "source_tool_id": self.source_tool_id,
            "target_tool_id": self.target_tool_id,
            "label": self.label,
        }
