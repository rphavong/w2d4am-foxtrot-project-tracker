# Foxtrot Project Tracker

A local Flask + PostgreSQL JSON API that records the projects I build in the
Code Platoon Foxtrot cohort: which tools each project used, why I used them,
and how the tools connect. `GET /projects/<id>/graph` returns the connections
as nodes and edges so a frontend can draw a diagram later (Week 3).

## Stack

Python · Flask · Flask-SQLAlchemy · psycopg 3 · PostgreSQL · python-dotenv · pytest

## Setup (macOS, Homebrew PostgreSQL)

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install packages
pip install -r requirements.txt

# 3. Create the databases (app + tests)
createdb project_tracker
createdb project_tracker_test

# 4. Configure the database URL
cp .env.example .env
#    Edit .env if your PostgreSQL username isn't robertphavong.
#    Find it with:  psql -d postgres -c "SELECT current_user;"

# 5. Create the tables and load the sample project
python create_db.py
python seed.py

# 6. Start the server (http://127.0.0.1:8000)
python app.py
```

> **Database URL:** it must start with `postgresql+psycopg://`. A plain
> `postgresql://` URL makes SQLAlchemy look for psycopg2, which isn't installed.
> The app checks this at startup and stops with a clear error if it's wrong.

## Try it

```bash
curl http://localhost:8000/projects
curl http://localhost:8000/projects/1          # project + its tools + connections
curl http://localhost:8000/projects/1/graph    # nodes and edges

curl -X POST http://localhost:8000/tools \
  -H "Content-Type: application/json" \
  -d '{"name": "Docker", "category": "container", "description": "Packages an app and its dependencies into a container."}'
```

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET / POST | `/projects` | List or create projects |
| GET / PATCH / DELETE | `/projects/<id>` | Read (with tools and connections), update or delete one project |
| GET / POST | `/tools` | List or create tools |
| GET / PATCH / DELETE | `/tools/<id>` | Read, update or delete one tool |
| POST | `/projects/<id>/tools` | Attach a tool: `{"tool_id": 1, "why": "..."}` |
| PATCH / DELETE | `/projects/<id>/tools/<tool_id>` | Edit the `why` note or detach the tool |
| POST | `/projects/<id>/connections` | Add a connection: `{"source_tool_id": 1, "target_tool_id": 2, "label": "..."}` |
| DELETE | `/projects/<id>/connections/<conn_id>` | Remove a connection |
| GET | `/projects/<id>/graph` | `{"nodes": [...], "edges": [...]}` |

## Rules the API enforces

- Deleting a project also deletes its tool links and connections.
- Deleting a tool that any project uses returns **409 Conflict**.
- Detaching a tool that still has connections in that project returns **409 Conflict**.
- A tool can't be attached to the same project twice (**409**).
- A connection needs two different tools, both already attached to the project (**400**).
- Tool names are unique (**409**).

## Tests

```bash
pytest
```

Tests use `TEST_DATABASE_URL` and drop/recreate its tables on every run, so
never point it at your real database.
