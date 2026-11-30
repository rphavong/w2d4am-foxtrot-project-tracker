"""JSON API routes for the Foxtrot Project Tracker.

Routes live in a Blueprint (a group of routes) so app.py can attach them to
whichever app it creates: the real one, or a test one.
"""
from flask import Blueprint, abort, jsonify, request
from sqlalchemy import or_

from models import Project, ProjectTool, Tool, ToolConnection, db

api = Blueprint("api", __name__)


def get_json_body():
    """Return the request's JSON body as a dict, or stop with a 400 error."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Request body must be a JSON object.")
    return data


def require_text(data, field):
    """Return a required, non-empty text field from the body, or stop with 400."""
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        abort(400, description=f"'{field}' is required.")
    return value.strip()


# ---------------------------------------------------------------- projects --

@api.get("/projects")
def list_projects():
    projects = Project.query.order_by(Project.id).all()
    return jsonify([p.to_dict() for p in projects])


@api.post("/projects")
def create_project():
    data = get_json_body()
    project = Project(
        name=require_text(data, "name"),
        description=data.get("description"),
        repo_url=data.get("repo_url"),
    )
    db.session.add(project)
    db.session.commit()
    return jsonify(project.to_dict()), 201


@api.get("/projects/<int:project_id>")
def get_project(project_id):
    project = db.get_or_404(Project, project_id)
    # include_details adds the project's tools (with "why") and connections.
    return jsonify(project.to_dict(include_details=True))


@api.patch("/projects/<int:project_id>")
def update_project(project_id):
    project = db.get_or_404(Project, project_id)
    data = get_json_body()
    if "name" in data:
        project.name = require_text(data, "name")
    if "description" in data:
        project.description = data["description"]
    if "repo_url" in data:
        project.repo_url = data["repo_url"]
    db.session.commit()
    return jsonify(project.to_dict())


@api.delete("/projects/<int:project_id>")
def delete_project(project_id):
    project = db.get_or_404(Project, project_id)
    db.session.delete(project)  # cascades to project_tools and tool_connections
    db.session.commit()
    return "", 204


# ------------------------------------------------------------------- tools --

@api.get("/tools")
def list_tools():
    tools = Tool.query.order_by(Tool.name).all()
    return jsonify([t.to_dict() for t in tools])


@api.post("/tools")
def create_tool():
    data = get_json_body()
    name = require_text(data, "name")
    if Tool.query.filter_by(name=name).first():
        abort(409, description=f"A tool named '{name}' already exists.")
    tool = Tool(
        name=name,
        category=data.get("category"),
        description=data.get("description"),
    )
    db.session.add(tool)
    db.session.commit()
    return jsonify(tool.to_dict()), 201


@api.get("/tools/<int:tool_id>")
def get_tool(tool_id):
    tool = db.get_or_404(Tool, tool_id)
    return jsonify(tool.to_dict())


@api.patch("/tools/<int:tool_id>")
def update_tool(tool_id):
    tool = db.get_or_404(Tool, tool_id)
    data = get_json_body()
    if "name" in data:
        name = require_text(data, "name")
        existing = Tool.query.filter_by(name=name).first()
        if existing and existing.id != tool.id:
            abort(409, description=f"A tool named '{name}' already exists.")
        tool.name = name
    if "category" in data:
        tool.category = data["category"]
    if "description" in data:
        tool.description = data["description"]
    db.session.commit()
    return jsonify(tool.to_dict())


@api.delete("/tools/<int:tool_id>")
def delete_tool(tool_id):
    tool = db.get_or_404(Tool, tool_id)
    # Plan decision: refuse to delete a tool that any project still uses.
    if tool.project_tools:
        abort(409, description="This tool is attached to a project. Detach it first.")
    db.session.delete(tool)
    db.session.commit()
    return "", 204


# ------------------------------------------------- tools on a project --

@api.post("/projects/<int:project_id>/tools")
def attach_tool(project_id):
    db.get_or_404(Project, project_id)
    data = get_json_body()
    tool_id = data.get("tool_id")
    if not isinstance(tool_id, int):
        abort(400, description="'tool_id' (a number) is required.")
    db.get_or_404(Tool, tool_id)
    if db.session.get(ProjectTool, (project_id, tool_id)):
        abort(409, description="That tool is already attached to this project.")
    link = ProjectTool(project_id=project_id, tool_id=tool_id, why=data.get("why"))
    db.session.add(link)
    db.session.commit()
    return jsonify(link.to_dict()), 201


@api.patch("/projects/<int:project_id>/tools/<int:tool_id>")
def update_why(project_id, tool_id):
    link = db.get_or_404(ProjectTool, (project_id, tool_id))
    data = get_json_body()
    if "why" in data:
        link.why = data["why"]
    db.session.commit()
    return jsonify(link.to_dict())


@api.delete("/projects/<int:project_id>/tools/<int:tool_id>")
def detach_tool(project_id, tool_id):
    link = db.get_or_404(ProjectTool, (project_id, tool_id))
    # Detaching a tool that still has connections would leave edges pointing
    # at a node that no longer exists, so refuse until they're removed.
    in_use = ToolConnection.query.filter(
        ToolConnection.project_id == project_id,
        or_(
            ToolConnection.source_tool_id == tool_id,
            ToolConnection.target_tool_id == tool_id,
        ),
    ).first()
    if in_use:
        abort(409, description="Remove this tool's connections in this project first.")
    db.session.delete(link)
    db.session.commit()
    return "", 204


# ------------------------------------------------- connections --

@api.post("/projects/<int:project_id>/connections")
def create_connection(project_id):
    db.get_or_404(Project, project_id)
    data = get_json_body()
    source_id = data.get("source_tool_id")
    target_id = data.get("target_tool_id")
    if not isinstance(source_id, int) or not isinstance(target_id, int):
        abort(400, description="'source_tool_id' and 'target_tool_id' (numbers) are required.")
    if source_id == target_id:
        abort(400, description="A tool can't connect to itself.")
    # Both tools must already be attached, or the graph would have edges
    # pointing at nodes that don't exist.
    for tool_id in (source_id, target_id):
        if not db.session.get(ProjectTool, (project_id, tool_id)):
            abort(400, description=f"Tool {tool_id} is not attached to this project.")
    connection = ToolConnection(
        project_id=project_id,
        source_tool_id=source_id,
        target_tool_id=target_id,
        label=data.get("label"),
    )
    db.session.add(connection)
    db.session.commit()
    return jsonify(connection.to_dict()), 201


@api.delete("/projects/<int:project_id>/connections/<int:conn_id>")
def delete_connection(project_id, conn_id):
    connection = db.get_or_404(ToolConnection, conn_id)
    if connection.project_id != project_id:
        abort(404)
    db.session.delete(connection)
    db.session.commit()
    return "", 204


# ------------------------------------------------- graph --

@api.get("/projects/<int:project_id>/graph")
def project_graph(project_id):
    project = db.get_or_404(Project, project_id)
    nodes = [
        {"id": pt.tool_id, "label": pt.tool.name, "why": pt.why}
        for pt in project.project_tools
    ]
    edges = [
        {"source": c.source_tool_id, "target": c.target_tool_id, "label": c.label}
        for c in project.connections
    ]
    return jsonify({"nodes": nodes, "edges": edges})
