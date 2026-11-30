"""Test for GET /projects/<id>/graph (plan, section 7).

Uses a SEPARATE database (TEST_DATABASE_URL) because every test run
drops and recreates its tables.
"""
import os

import pytest
from dotenv import load_dotenv

from app import create_app
from models import Project, ProjectTool, Tool, ToolConnection, db

load_dotenv()


@pytest.fixture
def client():
    test_url = os.environ.get("TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("TEST_DATABASE_URL is not set (see README).")
    app = create_app(database_url=test_url)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_graph_returns_nodes_and_edges(client):
    flask_tool = Tool(name="Flask", category="framework")
    pg_tool = Tool(name="PostgreSQL", category="database")
    project = Project(name="Demo")
    db.session.add_all([flask_tool, pg_tool, project])
    db.session.flush()
    db.session.add_all([
        ProjectTool(project_id=project.id, tool_id=flask_tool.id, why="routes"),
        ProjectTool(project_id=project.id, tool_id=pg_tool.id, why="storage"),
        ToolConnection(
            project_id=project.id,
            source_tool_id=flask_tool.id,
            target_tool_id=pg_tool.id,
            label="reads data from",
        ),
    ])
    db.session.commit()

    response = client.get(f"/projects/{project.id}/graph")

    assert response.status_code == 200
    body = response.get_json()
    assert sorted(n["label"] for n in body["nodes"]) == ["Flask", "PostgreSQL"]
    assert body["edges"] == [
        {"source": flask_tool.id, "target": pg_tool.id, "label": "reads data from"}
    ]


def test_graph_missing_project_returns_404(client):
    response = client.get("/projects/999/graph")
    assert response.status_code == 404
