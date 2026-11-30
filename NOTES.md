# Foxtrot Project Tracker – Notes

## Day 4 AM plan

# Project Tracker API: Plan

**1) Product idea**
A local JSON API that records each Code Platoon project I build, the tools it used, why I picked each one, and how the tools connect, with the connections returned as nodes and edges so a frontend can draw a diagram later.

**2) MVP features**
1. Create, read, update and delete projects (name, description, repo URL).
2. Keep one shared list of tools (Flask, PostgreSQL, psycopg…) so each tool is stored once and reused across projects.
3. Attach tools to a project, with a short note on why that tool was used *in that project*.
4. Record connections between two tools within a project, such as psycopg → PostgreSQL, labeled "lets SQLAlchemy talk to PostgreSQL".
5. `GET /projects/<id>/graph` returns `{ "nodes": [...], "edges": [...] }` for that project.

**3) Non-goals for today**
- No frontend, HTML pages or diagram rendering.
- No user accounts, login or deployment. It runs locally for one person.
- No database migration tool (Flask-Migrate/Alembic). A `db.create_all()` setup script is enough.

**4) Main routes**

| Method | Path | Purpose |
|---|---|---|
| GET / POST | `/projects` | List or create projects |
| GET / PATCH / DELETE | `/projects/<id>` | Read, update or delete one project |
| GET / POST | `/tools` | List or create tools |
| GET / PATCH / DELETE | `/tools/<id>` | Read, update or delete one tool |
| POST | `/projects/<id>/tools` | Attach a tool with a `why` note |
| PATCH / DELETE | `/projects/<id>/tools/<tool_id>` | Edit the `why` note or detach the tool |
| POST | `/projects/<id>/connections` | Add a connection between two tools |
| DELETE | `/projects/<id>/connections/<conn_id>` | Remove a connection |
| GET | `/projects/<id>/graph` | Nodes and edges JSON |

**5) Tables and how they relate**
- **projects**: `id`, `name`, `description`, `repo_url`, `created_at`
- **tools**: `id`, `name` (unique), `category` (e.g. framework, database, driver), `description` (what this tool is)
- **project_tools**: `project_id` → projects, `tool_id` → tools, `why` (text). This join table makes projects and tools many-to-many. The `why` note lives here because the reason for using a tool changes from project to project.
- **tool_connections**: `id`, `project_id` → projects, `source_tool_id` → tools, `target_tool_id` → tools, `label`. Connections belong to a project because the same two tools can be connected differently in different projects.

For the graph route, each row in `project_tools` becomes a **node** (`id`, `label`, `why`), and each row in `tool_connections` becomes an **edge** (`source`, `target`, `label`).

Deleting a project should also delete its `project_tools` and `tool_connections` rows (cascade).

**6) Risk to watch**
**The psycopg version and the database URL must match.** By default, SQLAlchemy treats `postgresql://...` as a request for **psycopg2**. If you install `psycopg` (version 3), the URL has to be `postgresql+psycopg://user:pass@localhost/dbname`. If it isn't, the app fails at startup with a "No module named psycopg2" error. Put the exact URL in the README and in a `.env.example` file.

**7) Decisions (added after review)**
- Allowed packages: Flask, Flask-SQLAlchemy, psycopg[binary], python-dotenv, pytest
- tools gets a `description` column ("what this tool is")
- Deleting a tool that is attached to any project returns 409 Conflict
- project_tools primary key = (project_id, tool_id); connections require source ≠ target
- `seed.py` loads the Lesson 2 flask-server project as sample data
- One pytest test for GET /projects/<id>/graph

A smaller related check: when a connection is created, make sure both tools are already attached to that project. Otherwise the graph will contain edges that point to nodes that don't exist.