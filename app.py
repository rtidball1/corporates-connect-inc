import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium", css_file="assets/styles.css")


@app.cell
def _():
    import html
    import json
    import os
    from datetime import datetime

    import altair as alt
    import duckdb
    import marimo as mo
    import requests
    from dotenv import load_dotenv

    # Assigning to "_" (instead of leaving load_dotenv() as the last line)
    # stops marimo from displaying its True/False return value as this
    # cell's output, right above the new header.
    _ = load_dotenv()
    return alt, datetime, duckdb, html, json, mo, os, requests


@app.cell
def _(datetime, html, mo, people, person):
    # This cell is placed near the top of the file on purpose, so the
    # gradient greeting banner is the first thing on the page. Marimo
    # doesn't run cells in file order — it runs them in the order their
    # variables depend on each other — so this still works even though
    # `person` and `people` are *created* by cells further down.
    _hour = datetime.now().hour
    if _hour < 12:
        _mood, _mood_word = "morning", "Morning"
    elif _hour < 17:
        _mood, _mood_word = "afternoon", "Afternoon"
    else:
        _mood, _mood_word = "evening", "Evening"

    _first_name = None
    if person.value is not None:
        for _person_id, _name in people:
            if _person_id == person.value:
                _first_name = _name.split(" ")[0]

    if _first_name:
        _hero_class = f"cc-hero cc-hero--{_mood}"
        _headline = f"Good {_mood_word},<br>{html.escape(_first_name)}"
        _sub = "Here is what needs your attention today."
    else:
        _hero_class = "cc-hero cc-hero--neutral"
        _headline = "Welcome to<br>Corporates Connect"
        _sub = "Choose your name below to see your tasks."

    mo.Html(
        f"""
        <div class="{_hero_class}">
          <div class="cc-hero-top">
            <span>Corporates Connect</span>
            <span class="cc-hero-icon">👤</span>
          </div>
          <div class="cc-hero-greeting">{_headline}</div>
          <div class="cc-hero-sub">{_sub}</div>
        </div>
        """
    )
    return


@app.cell
def _(mo):
    # Reactive counter. Every form below calls set_data_version after a
    # successful insert/update, which makes any cell that calls
    # get_data_version() re-run and pick up the change, with no page reload.
    get_data_version, set_data_version = mo.state(0)
    # One status message per form, kept separate from get_data_version. A
    # form's dropdown can depend on get_data_version (to refresh its
    # options) and also be read by that same form's insert cell; if the
    # confirmation message lived in that insert cell's own output, the
    # dropdown refresh would re-run the insert cell a second time (with the
    # button already consumed) and blank the message out. Keeping each
    # message in its own state, read by a separate display cell, avoids that.
    get_task_message, set_task_message = mo.state("")
    get_ambassador_message, set_ambassador_message = mo.state("")
    get_colead_message, set_colead_message = mo.state("")
    get_new_project_message, set_new_project_message = mo.state("")
    return (
        get_ambassador_message,
        get_colead_message,
        get_data_version,
        get_new_project_message,
        get_task_message,
        set_ambassador_message,
        set_colead_message,
        set_data_version,
        set_new_project_message,
        set_task_message,
    )


@app.cell
def _(duckdb, get_data_version, mo):
    get_data_version()
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        people = _connection.execute(
            "SELECT person_id, first_name || ' ' || last_name AS name FROM people ORDER BY name"
        ).fetchall()

    person = mo.ui.dropdown(
        options={name: person_id for person_id, name in people},
        label="Ambassador",
    )
    return people, person


@app.cell
def _(duckdb, get_data_version, mo):
    get_data_version()
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        all_projects = _connection.execute(
            "SELECT project_id, name FROM projects ORDER BY name"
        ).fetchall()
    return (all_projects,)


@app.cell
def _(duckdb, get_data_version, mo, person):
    get_data_version()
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
    return (project,)


@app.cell
def _(duckdb, get_data_version, person, project):
    get_data_version()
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
def _(event, html, mo, person, project):
    # Ambassador + project picker, with event details (and any public
    # holiday overlap) shown underneath once a project is chosen.
    _event_html = ""
    if event:
        _name, _city, _region, _country, _event_date, _holiday_name = event[0]
        _event_html = (
            "<div class='cc-helper' style='margin-top:16px;'>"
            f"<strong>{html.escape(_name)}</strong> &middot; "
            f"{html.escape(str(_event_date))} &middot; "
            f"{html.escape(_city)}, {html.escape(_region)}, {html.escape(_country)}"
        )
        if _holiday_name:
            _event_html += f"<br>⚠️ Overlaps with the public holiday: {html.escape(_holiday_name)}"
        _event_html += "</div>"

    _picker = mo.hstack([person, project])

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Choose an ambassador &amp; project</div>
          <div style="margin-top:12px;">{_picker}</div>
          {_event_html}
        </div>
        """
    )
    return


@app.cell
def _(completed_rows, mo, todo_rows):
    _total = len(todo_rows) + len(completed_rows)
    if todo_rows:
        _body = f"{mo.ui.table([{'Task': row[1], 'Due': str(row[2])} for row in todo_rows], selection=None)}"
    else:
        _body = (
            "<div class='cc-empty'><span class='cc-empty-icon'>✅</span>"
            "Nothing open right now. New tasks will show up here.</div>"
        )

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-head">
            <div class="cc-card-title">Tasks to do</div>
            <span class="cc-card-chip">{len(todo_rows)}/{_total}</span>
          </div>
          {_body}
        </div>
        """
    )
    return


@app.cell
def _(completed_rows, mo, todo_rows):
    _total = len(todo_rows) + len(completed_rows)
    if completed_rows:
        _body = f"{mo.ui.table([{'Task': row[1], 'Due': str(row[2])} for row in completed_rows], selection=None)}"
    else:
        _body = (
            "<div class='cc-empty'><span class='cc-empty-icon'>🗂️</span>"
            "Nothing completed yet. Finished tasks will show up here.</div>"
        )

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-head">
            <div class="cc-card-title">Tasks completed</div>
            <span class="cc-card-chip">{len(completed_rows)}/{_total}</span>
          </div>
          {_body}
        </div>
        """
    )
    return


@app.cell
def _(alt, duckdb, get_data_version, person, project):
    get_data_version()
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
    return (chart,)


@app.cell
def _(chart, mo):
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Task status at a glance</div>
          <div style="margin-top:8px;">{mo.as_html(chart)}</div>
        </div>
        """
    )
    return


@app.cell
def _(duckdb, get_data_version):
    get_data_version()
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        sql_count = _connection.execute("SELECT count(*) FROM people").fetchone()[0]

    person_count_by_loop = 0
    with open("db/data/people.csv", newline="") as file:
        import csv
        for row in csv.DictReader(file):
            person_count_by_loop += 1

    agrees = sql_count == person_count_by_loop
    return agrees, person_count_by_loop, sql_count


@app.cell
def _(mo, event):
    default_city = event[0][1] if event else "Vancouver"
    city = mo.ui.text(value=default_city, label="City")
    audience = mo.ui.text(value="young professionals and interns", label="Target audience")
    theme = mo.ui.text(value="career and community", label="Event theme")
    return audience, city, theme


@app.cell
def _(mo):
    # mo.ui.run_button, not mo.ui.button: a plain mo.ui.button's .value stays
    # None forever unless you pass value=/on_click=, so clicking it would
    # never actually run the "if generate.value:" check below. run_button is
    # built for this "do it once per click" case.
    generate = mo.ui.run_button(label="Generate promotion ideas")
    return (generate,)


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
    return (ai_output,)


@app.cell
def _(ai_output, audience, city, generate, mo, theme):
    _controls = mo.vstack([mo.hstack([city, audience, theme]), generate])
    _result = mo.md(ai_output) if ai_output else mo.md("_Choose inputs, then generate ideas._")
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Generate promotion ideas</div>
          <div class="cc-helper">Sends the city, audience, and theme to OpenRouter and asks for ideas plus organizations to research.</div>
          <div style="margin-top:14px;">{_controls}</div>
          <div style="margin-top:14px;">{_result}</div>
        </div>
        """
    )
    return


@app.cell
def _(mo):
    custom_task = mo.ui.text(
        value="",
        label="Task to add",
        placeholder="Example: Research one Vancouver community organization",
    )
    # run_button (not mo.ui.button) so a click reliably runs the insert cell
    # below exactly once, the same fix applied to "Generate promotion ideas".
    add_task = mo.ui.run_button(label="Add task to project")
    return add_task, custom_task


@app.cell
def _(
    add_task,
    custom_task,
    duckdb,
    get_data_version,
    person,
    project,
    set_data_version,
    set_task_message,
):
    if add_task.value:
        if person.value is None or project.value is None:
            set_task_message("Select an ambassador and a project above before adding a task.")
        elif not custom_task.value.strip():
            set_task_message("Type a task description before adding a task.")
        else:
            _description = custom_task.value.strip()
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
                    [next_id, project.value, _description, person.value],
                )
            set_task_message(f"Added task: {_description}")
            set_data_version(get_data_version() + 1)
    return


@app.cell
def _(add_task, custom_task, get_task_message, mo):
    _msg = mo.md(get_task_message()) if get_task_message() else mo.md("")
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Add a task to this project</div>
          <div style="margin-top:12px;">{mo.hstack([custom_task, add_task])}</div>
          <div class="cc-message">{_msg}</div>
        </div>
        """
    )
    return


@app.cell
def _(duckdb, mo):
    # Offer only role values that already exist in the people table. Not
    # wired to get_data_version: that would re-run this cell (and clear
    # whatever the founder is mid-typing below) every time *any* form on the
    # page makes a change, not just this one.
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        role_rows = _connection.execute("SELECT DISTINCT role FROM people ORDER BY role").fetchall()
    existing_roles = []
    for _role_row in role_rows:
        existing_roles.append(_role_row[0])

    new_first_name = mo.ui.text(label="First name", placeholder="Jordan")
    new_last_name = mo.ui.text(label="Last name", placeholder="Lee")
    new_email = mo.ui.text(label="Work email", placeholder="jordan.lee@corporatesconnect.org")
    new_role = mo.ui.dropdown(options=existing_roles, value="Ambassador", label="Role")
    add_ambassador = mo.ui.run_button(label="Add ambassador")
    return add_ambassador, new_email, new_first_name, new_last_name, new_role


@app.cell
def _(
    add_ambassador,
    duckdb,
    get_data_version,
    new_email,
    new_first_name,
    new_last_name,
    new_role,
    set_ambassador_message,
    set_data_version,
):
    if add_ambassador.value:
        _first = new_first_name.value.strip()
        _last = new_last_name.value.strip()
        _email = new_email.value.strip()
        _role = new_role.value
        if not _first or not _last or not _email or not _role:
            set_ambassador_message(
                "Enter a first name, last name, work email, and role before adding an ambassador."
            )
        else:
            try:
                with duckdb.connect("db/database.duckdb") as _connection:
                    next_person_id = _connection.execute(
                        "SELECT COALESCE(MAX(person_id), 0) + 1 FROM people"
                    ).fetchone()[0]
                    _connection.execute(
                        """
                        INSERT INTO people
                        (person_id, first_name, last_name, work_email, role)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        [next_person_id, _first, _last, _email, _role],
                    )
                set_ambassador_message(f"Added {_first} {_last} as an ambassador.")
                set_data_version(get_data_version() + 1)
            except duckdb.ConstraintException:
                set_ambassador_message(
                    f"{_email} is already used by another person. Choose a different work email."
                )
    return


@app.cell
def _(
    add_ambassador,
    get_ambassador_message,
    mo,
    new_email,
    new_first_name,
    new_last_name,
    new_role,
):
    _msg = mo.md(get_ambassador_message()) if get_ambassador_message() else mo.md("")
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Add an ambassador</div>
          <div style="margin-top:12px;">{mo.vstack([mo.hstack([new_first_name, new_last_name, new_email, new_role]), add_ambassador])}</div>
          <div class="cc-message">{_msg}</div>
        </div>
        """
    )
    return


@app.cell
def _(all_projects, mo, people):
    colead_project = mo.ui.dropdown(
        options={name: project_id for project_id, name in all_projects},
        label="Event / project",
    )
    colead_person = mo.ui.dropdown(
        options={name: person_id for person_id, name in people},
        label="Ambassador",
    )
    assign_colead = mo.ui.run_button(label="Assign as co-lead")
    return assign_colead, colead_person, colead_project


@app.cell
def _(
    all_projects,
    assign_colead,
    colead_person,
    colead_project,
    duckdb,
    get_data_version,
    people,
    set_colead_message,
    set_data_version,
):
    if assign_colead.value:
        if colead_project.value is None or colead_person.value is None:
            set_colead_message("Select an event/project and an ambassador before assigning a co-lead.")
        else:
            _project_name = ""
            for _project_id, _name in all_projects:
                if _project_id == colead_project.value:
                    _project_name = _name
            _person_name = ""
            for _person_id, _name in people:
                if _person_id == colead_person.value:
                    _person_name = _name
            with duckdb.connect("db/database.duckdb") as _connection:
                _existing = _connection.execute(
                    "SELECT 1 FROM project_members WHERE person_id = ? AND project_id = ?",
                    [colead_person.value, colead_project.value],
                ).fetchone()
                if _existing:
                    _connection.execute(
                        "UPDATE project_members SET role = ? WHERE person_id = ? AND project_id = ?",
                        ["Co-Lead", colead_person.value, colead_project.value],
                    )
                else:
                    _connection.execute(
                        "INSERT INTO project_members (person_id, project_id, role) VALUES (?, ?, ?)",
                        [colead_person.value, colead_project.value, "Co-Lead"],
                    )
            set_colead_message(f"Marked {_person_name} as co-lead on {_project_name}.")
            set_data_version(get_data_version() + 1)
    return


@app.cell
def _(assign_colead, colead_person, colead_project, get_colead_message, mo):
    _msg = mo.md(get_colead_message()) if get_colead_message() else mo.md("")
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Assign a co-lead to an event</div>
          <div style="margin-top:12px;">{mo.vstack([mo.hstack([colead_project, colead_person]), assign_colead])}</div>
          <div class="cc-message">{_msg}</div>
        </div>
        """
    )
    return


@app.cell
def _(mo):
    # projects columns are name, category, status (project_id is automatic).
    # "City"/"target audience"/"event theme" above are only AI-prompt inputs,
    # not projects columns, so they are not reused here.
    new_project_name = mo.ui.text(label="Name", placeholder="Seattle Ambassador Meetup")
    new_project_category = mo.ui.dropdown(
        options=["Event", "Project"], value="Event", label="Category"
    )
    new_project_status = mo.ui.text(value="active", label="Status")
    create_project = mo.ui.run_button(label="Create event/project")
    return create_project, new_project_category, new_project_name, new_project_status


@app.cell
def _(
    create_project,
    duckdb,
    get_data_version,
    new_project_category,
    new_project_name,
    new_project_status,
    person,
    set_data_version,
    set_new_project_message,
):
    if create_project.value:
        _name = new_project_name.value.strip()
        _category = new_project_category.value
        _status = new_project_status.value.strip()
        if not _name or not _category or not _status:
            set_new_project_message("Enter a name, category, and status before creating a project.")
        elif person.value is None:
            set_new_project_message(
                "Select an ambassador above first, so they can be linked to the new project "
                "and it shows up in their Project list."
            )
        else:
            with duckdb.connect("db/database.duckdb") as _connection:
                next_project_id = _connection.execute(
                    "SELECT COALESCE(MAX(project_id), 0) + 1 FROM projects"
                ).fetchone()[0]
                _connection.execute(
                    "INSERT INTO projects (project_id, name, category, status) VALUES (?, ?, ?, ?)",
                    [next_project_id, _name, _category, _status],
                )
                _connection.execute(
                    "INSERT INTO project_members (person_id, project_id, role) VALUES (?, ?, ?)",
                    [person.value, next_project_id, "Co-Lead"],
                )
            set_new_project_message(f"Created project: {_name}.")
            set_data_version(get_data_version() + 1)
    return


@app.cell
def _(
    create_project,
    get_new_project_message,
    mo,
    new_project_category,
    new_project_name,
    new_project_status,
):
    _msg = mo.md(get_new_project_message()) if get_new_project_message() else mo.md("")
    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Create a new event/project</div>
          <div style="margin-top:12px;">{mo.vstack([mo.hstack([new_project_name, new_project_category, new_project_status]), create_project])}</div>
          <div class="cc-message">{_msg}</div>
        </div>
        """
    )
    return


@app.cell
def _(agrees, before_members, before_tasks, completed_rows, mo, person_count_by_loop, sql_count, todo_rows):
    # Grading-only details, tucked into a collapsed accordion so the
    # everyday ambassador view stays clean. The counts above still run on
    # every page load either way — collapsing only hides the text, it
    # doesn't skip the computation.
    _joined_rows = len(todo_rows) + len(completed_rows)
    _note = ""
    if not agrees:
        _note = (
            " (Expected once you add ambassadors through the app below: the "
            "CSV is the original load, so the live table grows past it.)"
        )
    _content = mo.md(
        f"**Join row counts:** project_members has {before_members} rows; "
        f"tasks has {before_tasks} rows; the task/project/person join currently "
        f"shows {_joined_rows} rows for the selected ambassador and project.\n\n"
        f"**Number check:** the SQL count of people is {sql_count}. "
        f"The Python loop count of the same CSV is {person_count_by_loop}. "
        f"They agree: **{agrees}**.{_note}"
    )
    mo.accordion({"Data check (for grading)": _content})
    return


if __name__ == "__main__":
    app.run()
