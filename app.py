import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    import os

    import altair as alt
    import duckdb
    import marimo as mo
    import requests
    from dotenv import load_dotenv

    load_dotenv()
    return alt, duckdb, json, mo, os, requests


@app.cell
def _(mo):
    mo.md(
        """
        # Corporates Connect

        Choose an ambassador, select a project, and see assigned work.
        """
    )
    return


@app.cell
def _(duckdb, mo):
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        people = _connection.execute(
            "SELECT person_id, first_name || ' ' || last_name AS name FROM people ORDER BY name"
        ).fetchall()

    person = mo.ui.dropdown(
        options={name: person_id for person_id, name in people},
        label="Ambassador",
    )
    person
    return person,


@app.cell
def _(duckdb, mo, person):
    _person_id = person.value
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        projects = _connection.execute(
            """
            SELECT p.project_id, p.name
            FROM projects p
            JOIN project_members pm ON pm.project_id = p.project_id
            WHERE pm.person_id = ?
            ORDER BY p.name
            """,
            [_person_id],
        ).fetchall()

    project = mo.ui.dropdown(
        options={name: project_id for project_id, name in projects},
        label="Project",
    )
    project
    return project,


@app.cell
def _(duckdb, person, project):
    _person_id = person.value
    _project_id = project.value

    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        before_members = _connection.execute(
            "SELECT count(*) FROM project_members"
        ).fetchone()[0]
        before_tasks = _connection.execute(
            "SELECT count(*) FROM tasks"
        ).fetchone()[0]
        tasks = _connection.execute(
            """
            SELECT t.task_id, t.description, t.due_date,
                   t.completed_date IS NOT NULL AS completed,
                   p.name AS project_name,
                   person.first_name || ' ' || person.last_name AS assignee
            FROM tasks t
            JOIN projects p ON p.project_id = t.project_id
            JOIN people person ON person.person_id = t.assigned_to
            JOIN project_members pm
              ON pm.project_id = t.project_id
             AND pm.person_id = t.assigned_to
            WHERE t.assigned_to = ?
              AND t.project_id = ?
            ORDER BY t.completed_date IS NOT NULL, t.due_date
            """,
            [_person_id, _project_id],
        ).fetchall()
        event = _connection.execute(
            """
            SELECT e.name, e.city, e.province_or_state, e.country, e.event_date,
                   h.name AS holiday_name
            FROM events e
            LEFT JOIN public_holidays h
              ON h.country = e.country
             AND h.holiday_date = e.event_date
            WHERE e.project_id = ?
            """,
            [_project_id],
        ).fetchall()

    todo_rows = [row for row in tasks if not row[3]]
    completed_rows = [row for row in tasks if row[3]]
    return (
        before_members,
        before_tasks,
        completed_rows,
        event,
        todo_rows,
    )


@app.cell
def _(mo, todo_rows, completed_rows, before_members, before_tasks, event):
    sections = []
    joined_rows = len(todo_rows) + len(completed_rows)
    sections.append(mo.md(
        f"**Join row counts:** project_members has {before_members} rows; "
        f"tasks has {before_tasks} rows; the task/project/person join currently shows {joined_rows} rows."
    ))
    if event:
        name, event_city, region, country, event_date, holiday_name = event[0]
        sections.append(mo.md(f"### Event: {name}\n**Date:** {event_date}  \n**Place:** {event_city}, {region}, {country}"))
        if holiday_name:
            sections.append(mo.md(f"**Holiday overlap:** {holiday_name}"))

    sections.append(mo.md("## Tasks to do"))
    if todo_rows:
        sections.append(mo.ui.table(
            [{"Task": row[1], "Due": str(row[2])} for row in todo_rows],
            selection=None,
        ))
    else:
        sections.append(mo.md("No open tasks."))

    sections.append(mo.md("## Tasks completed"))
    if completed_rows:
        sections.append(mo.ui.table(
            [{"Task": row[1], "Due": str(row[2])} for row in completed_rows],
            selection=None,
        ))
    else:
        sections.append(mo.md("No completed tasks."))

    mo.hstack(sections, widths="equal")
    return


@app.cell
def _(alt, duckdb, person, project):
    _person_id = person.value
    _project_id = project.value
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        status_counts = _connection.execute(
            """
            SELECT
                CASE WHEN completed_date IS NULL THEN 'To do' ELSE 'Completed' END AS status,
                count(*) AS task_count
            FROM tasks
            WHERE assigned_to = ? AND project_id = ?
            GROUP BY status
            """,
            [_person_id, _project_id],
        ).fetchall()

    chart = alt.Chart(
        alt.Data(values=[{"status": row[0], "task_count": row[1]} for row in status_counts])
    ).mark_bar().encode(
        x=alt.X("status:N", title="Task status"),
        y=alt.Y("task_count:Q", title="Number of tasks"),
        color=alt.Color("status:N", legend=None),
    ).properties(height=220)
    chart
    return


@app.cell
def _(duckdb, mo):
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        sql_count = _connection.execute("SELECT count(*) FROM people").fetchone()[0]

    person_count_by_loop = 0
    with open("db/data/people.csv", newline="") as file:
        import csv
        for row in csv.DictReader(file):
            person_count_by_loop += 1

    agrees = sql_count == person_count_by_loop
    mo.md(
        f"## Number check\n"
        f"The SQL count is {sql_count}. "
        f"The Python loop count is {person_count_by_loop}. "
        f"They agree: **{agrees}**."
    )
    return


@app.cell
def _(mo, event):
    default_city = event[0][1] if event else "Vancouver"
    city = mo.ui.text(value=default_city, label="City")
    audience = mo.ui.text(value="young professionals and interns", label="Target audience")
    theme = mo.ui.text(value="career and community", label="Event theme")
    mo.hstack([city, audience, theme])
    return audience, city, theme


@app.cell
def _(audience, city, json, mo, os, requests, theme):
    generate = mo.ui.button(label="Generate promotion ideas")
    generate
    return generate,


@app.cell
def _(audience, city, generate, json, mo, os, requests, theme):
    ai_output = ""
    if generate.value:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            ai_output = "Add OPENROUTER_API_KEY to `.env` and restart the app before using AI."
        else:
            prompt = (
                f"Create promotion ideas for an event in {city.value}. "
                f"The target audience is {audience.value} and the theme is {theme.value}. "
                "Return JSON with keys ideas (an array of 3 short strings) "
                "and organizations (an array of 3 organization names or types to research)."
            )
            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "openai/gpt-4o-mini",
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                    },
                    timeout=30,
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                ai_output = "## Promotion ideas\n"
                ai_output += "\n".join("- " + idea for idea in parsed["ideas"])
                ai_output += "\n\n## Organizations to research\n"
                ai_output += "\n".join("- " + organization for organization in parsed["organizations"])
            except Exception as error:
                ai_output = f"AI request failed: {type(error).__name__}: {error}"

    mo.md(ai_output) if ai_output else mo.md("Choose inputs, then generate ideas.")
    return ai_output,


@app.cell
def _(mo, ai_output):
    custom_task = mo.ui.text(
        value="",
        label="Task to add",
        placeholder="Example: Research one Vancouver community organization",
    )
    add_task = mo.ui.button(label="Add task to project")
    mo.hstack([custom_task, add_task])
    return add_task, custom_task


@app.cell
def _(add_task, custom_task, duckdb, person, project):
    add_message = ""
    if add_task.value and custom_task.value.strip():
        with duckdb.connect("db/database.duckdb") as _connection:
            next_id = _connection.execute(
                "SELECT COALESCE(MAX(task_id), 0) + 1 FROM tasks"
            ).fetchone()[0]
            _connection.execute(
                """
                INSERT INTO tasks
                (task_id, project_id, description, assigned_to, due_date, completed_date)
                VALUES (?, ?, ?, ?, DATE '2027-06-30', NULL)
                """,
                [next_id, project.value, custom_task.value.strip(), person.value],
            )
        add_message = f"Added task: {custom_task.value.strip()}"
    add_message
    return


if __name__ == "__main__":
    app.run()
