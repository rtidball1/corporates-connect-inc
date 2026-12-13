import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium", css_file="assets/styles.css")


@app.cell
def _():
    import base64
    import html
    import json
    import os
    from datetime import datetime
    from urllib.parse import quote

    import altair as alt
    import duckdb
    import marimo as mo
    import requests
    from dotenv import load_dotenv

    # Assigning to "_" (instead of leaving load_dotenv() as the last line)
    # stops marimo from displaying its True/False return value as this
    # cell's output, right above the new header. override=True makes it
    # re-read .env every time this cell runs, instead of keeping whatever
    # key (even a blank one) was already loaded into this process the
    # first time it ran — without it, pasting a real key into .env after
    # starting the app would not take effect until a full process restart.
    _ = load_dotenv(override=True)
    return alt, base64, datetime, duckdb, html, json, mo, os, quote, requests


@app.cell
def _(datetime, get_selected_person_id, people):
    # Pulled out into its own cell so the greeting banner AND the "tasks to
    # do"/"tasks completed" cards further down can all use the same mood
    # (time-of-day gradient) and first name, instead of each recomputing it.
    _hour = datetime.now().hour
    if _hour < 12:
        mood, mood_word = "morning", "Morning"
    elif _hour < 17:
        mood, mood_word = "afternoon", "Afternoon"
    else:
        mood, mood_word = "evening", "Evening"

    ambassador_first_name = None
    _selected_id = get_selected_person_id()
    if _selected_id is not None:
        for _person_id, _name in people:
            if _person_id == _selected_id:
                ambassador_first_name = _name.split(" ")[0]
    return ambassador_first_name, mood, mood_word


@app.cell
def _(ambassador_first_name, html, mo, mood, mood_word):
    # This cell is placed near the top of the file on purpose, so the
    # gradient greeting banner is the first thing on the page. Marimo
    # doesn't run cells in file order — it runs them in the order their
    # variables depend on each other — so this still works even though
    # `ambassador_first_name` is *created* by a cell that itself depends on
    # `get_selected_person_id`, which is set further down.
    if ambassador_first_name:
        _hero_class = f"cc-hero cc-hero--{mood}"
        _headline = f"Good {mood_word},<br>{html.escape(ambassador_first_name)}"
        _sub = "Here is what needs your attention today."
    else:
        _hero_class = "cc-hero cc-hero--neutral"
        _headline = "Welcome to<br>Corporates Connect"
        _sub = "Type your name below to see your tasks. Trying it out? Use Taylor Chen."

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
    get_new_project_message, set_new_project_message = mo.state("")
    # Separate message for the "Mark as complete" button, for the same
    # reason get_task_message is kept separate from get_data_version.
    get_complete_message, set_complete_message = mo.state("")
    # Remembers which ambassador/project are picked, separately from the
    # widgets themselves. get_data_version() changing after ANY edit (even
    # an unrelated one, like adding a task) makes the project dropdown
    # below re-run and build a brand-new dropdown; without this, a fresh
    # dropdown has no selection, so the picker would reset to "--" after
    # every edit anywhere in the app.
    get_selected_person_id, set_selected_person_id = mo.state(None)
    get_selected_project_id, set_selected_project_id = mo.state(None)
    # Remembers what's typed in the ambassador search box, the same way as
    # above. Without this, adding a task (which bumps get_data_version())
    # would rebuild the search box with no value= and wipe out the typed
    # name, resetting the whole picker.
    get_person_search_text, set_person_search_text = mo.state("")
    # The AI's last answer, kept in state so it is still on screen after the
    # ambassador adds one of its ideas as a task. Otherwise the task insert
    # bumps get_data_version(), the event/city inputs are rebuilt, the AI
    # cell re-runs without a click, and the ideas would disappear.
    get_ai_result, set_ai_result = mo.state(
        {"ideas": [], "organizations": [], "message": "Choose inputs, then generate ideas."}
    )
    get_idea_message, set_idea_message = mo.state("")
    return (
        get_ai_result,
        get_idea_message,
        set_ai_result,
        set_idea_message,
        get_complete_message,
        get_data_version,
        get_new_project_message,
        get_person_search_text,
        get_selected_person_id,
        get_selected_project_id,
        get_task_message,
        set_complete_message,
        set_data_version,
        set_new_project_message,
        set_person_search_text,
        set_selected_person_id,
        set_selected_project_id,
        set_task_message,
    )


@app.cell
def _(duckdb, get_data_version, get_person_search_text, mo, set_person_search_text):
    get_data_version()
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        people = _connection.execute(
            "SELECT person_id, first_name || ' ' || last_name AS name FROM people ORDER BY name"
        ).fetchall()

    # A plain text box instead of a dropdown: type your full name and the
    # next cell looks it up, instead of opening/clicking through a list of
    # everyone's names. value=/on_change= keep the typed text from being
    # wiped out when get_data_version() changes elsewhere (e.g. right after
    # adding a task), the same way the project dropdown below keeps its
    # selection.
    person_search = mo.ui.text(
        value=get_person_search_text(),
        on_change=set_person_search_text,
        label="Ambassador",
        placeholder="Type your full name, e.g. Taylor Chen",
    )
    return people, person_search


@app.cell
def _(get_selected_person_id, mo, people, person_search, set_selected_person_id):
    # Resolves the typed text into a person_id. An exact (case-insensitive)
    # full-name match selects right away; anything else shows a short list
    # of close matches to pick from instead of guessing.
    _typed = person_search.value.strip()
    _exact_matches = [
        (person_id, name) for person_id, name in people if name.lower() == _typed.lower()
    ]
    _close_matches = []
    if _typed and not _exact_matches:
        _close_matches = [
            (person_id, name) for person_id, name in people if _typed.lower() in name.lower()
        ]

    # Every person_id this typed text could mean, whether it was resolved
    # automatically (an exact match) or needs a manual pick from the
    # suggestions list below (a close match). Used just below to tell a
    # real change in what's typed apart from this cell simply re-running.
    _candidate_ids = {person_id for person_id, _name in _exact_matches} | {
        person_id for person_id, _name in _close_matches
    }

    person_suggestions = None
    person_message = ""
    _resolved_id = None
    if not _typed:
        pass
    elif len(_exact_matches) == 1:
        _resolved_id = _exact_matches[0][0]
    elif len(_exact_matches) > 1:
        # Two ambassadors can share a full name; let them pick which one.
        # value= looks up the name for whichever one was already picked, so
        # that pick survives this cell re-running (see the comment below).
        _current_name = next(
            (name for person_id, name in _exact_matches if person_id == get_selected_person_id()),
            None,
        )
        person_suggestions = mo.ui.dropdown(
            options={name: person_id for person_id, name in _exact_matches},
            value=_current_name,
            label="More than one ambassador has that name — pick yours",
            on_change=set_selected_person_id,
        )
    elif _close_matches:
        _current_name = next(
            (
                name
                for person_id, name in _close_matches[:5]
                if person_id == get_selected_person_id()
            ),
            None,
        )
        person_suggestions = mo.ui.dropdown(
            options={name: person_id for person_id, name in _close_matches[:5]},
            value=_current_name,
            label="Did you mean one of these?",
            on_change=set_selected_person_id,
        )
    else:
        person_message = "No ambassador found with that name."

    # This cell re-runs any time the data version bumps (e.g. right after
    # adding a task), not just when the typed text changes. When the typed
    # name isn't an exact match, _resolved_id is always None here — so
    # unconditionally trusting it on every re-run was wiping out a name
    # someone had already picked from the suggestions dropdown above the
    # moment they added a task or created a project, since that bump
    # re-ran this cell and overwrote their pick with None. Now it only
    # touches the selection when what's typed no longer matches who's
    # currently selected (a real change), not on every unrelated re-run.
    if get_selected_person_id() not in _candidate_ids:
        if _resolved_id != get_selected_person_id():
            set_selected_person_id(_resolved_id)
    return person_message, person_suggestions


@app.cell
def _(
    duckdb,
    get_data_version,
    get_selected_person_id,
    get_selected_project_id,
    mo,
    set_selected_project_id,
):
    get_data_version()
    _person_id = get_selected_person_id()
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

    _options = {name: project_id for project_id, name in projects}

    # Same idea as the ambassador dropdown above: look up the name that
    # goes with the previously selected project_id so the selection survives
    # an edit elsewhere in the app.
    _selected_name = None
    for _name, _id in _options.items():
        if _id == get_selected_project_id():
            _selected_name = _name

    if _selected_name is None and len(_options) == 1:
        # The plan says an ambassador assigned to only one project should
        # be taken straight to it, instead of still having to pick it from
        # a dropdown that only offers one choice.
        ((_selected_name, _only_project_id),) = _options.items()
        if _only_project_id != get_selected_project_id():
            set_selected_project_id(_only_project_id)
    # If switching ambassador means the previously selected project_id
    # isn't one of THIS ambassador's projects, _selected_name stays None
    # above, so the dropdown correctly shows "--" — but on_change only
    # fires on a real click, so get_selected_project_id() would otherwise
    # keep holding that old, now-wrong, project_id. Clearing it here keeps
    # the remembered state matching what the dropdown visibly shows, so a
    # task added right after switching ambassadors (without re-picking a
    # project) can't silently attach to the wrong, previous project.
    elif _selected_name is None and get_selected_project_id() is not None:
        set_selected_project_id(None)

    project = mo.ui.dropdown(
        options=_options,
        value=_selected_name,
        label="Project",
        on_change=set_selected_project_id,
    )
    return (project,)


@app.cell
def _(duckdb, get_data_version, get_selected_person_id, project):
    get_data_version()
    _person_id = get_selected_person_id()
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
            SELECT e.name, e.city, e.province_or_state, e.country, e.event_date
            FROM events e
            WHERE e.project_id = ?
            """,
            [_project_id],
        ).fetchall()
        # Public holidays (the real data, from the Nager.Date API) within a
        # week either side of the event. A holiday counts if it is national
        # (no province/state listed) or is for the event's own province or
        # state, so a Quebec-only holiday is not flagged for a Toronto event.
        # The API writes regions as "CA-ON"/"US-MA"; events store "ON"/"MA".
        nearby_holidays = _connection.execute(
            """
            SELECT h.name, h.holiday_date,
                   h.holiday_date - e.event_date AS days_from_event
            FROM events e
            JOIN public_holidays h
              ON h.country = e.country
             AND coalesce(h.province_or_state, '')
                 IN ('', e.country || '-' || e.province_or_state)
             AND h.holiday_date BETWEEN e.event_date - INTERVAL 7 DAY
                                    AND e.event_date + INTERVAL 7 DAY
            WHERE e.project_id = ?
            ORDER BY h.holiday_date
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
        nearby_holidays,
        todo_rows,
    )


@app.cell
def _(
    event,
    html,
    mo,
    nearby_holidays,
    person_message,
    person_search,
    person_suggestions,
    project,
):
    # Ambassador search box + project picker, with event details (and any
    # public holidays within a week of the event) shown underneath once a
    # project is chosen.
    _event_html = ""
    if event:
        _name, _city, _region, _country, _event_date = event[0]
        _event_html = (
            "<div class='cc-helper' style='margin-top:16px;'>"
            f"<strong>{html.escape(_name)}</strong> &middot; "
            f"{html.escape(str(_event_date))} &middot; "
            f"{html.escape(_city)}, {html.escape(_region)}, {html.escape(_country)}"
        )
        for _holiday_name, _holiday_date, _days in nearby_holidays:
            if _days == 0:
                _when = "falls on the event date"
            elif _days > 0:
                _when = f"is {_days} day{'s' if _days != 1 else ''} after the event"
            else:
                _when = f"is {-_days} day{'s' if _days != -1 else ''} before the event"
            _icon = "⚠️" if _days == 0 else "📅"
            _event_html += (
                f"<br>{_icon} {html.escape(_holiday_name)} ({html.escape(str(_holiday_date))}) "
                f"{_when}. Plan promotion and attendance around it."
            )
        if not nearby_holidays:
            _event_html += "<br>No public holidays within a week of this event."
        _event_html += "</div>"

    # The suggestions dropdown only appears when the typed name needs
    # disambiguating (no exact match, or more than one ambassador shares a
    # name); otherwise it's just the search box and the project picker.
    _picker_items = [person_search]
    if person_suggestions is not None:
        _picker_items.append(person_suggestions)
    _picker_items.append(project)
    _picker = mo.hstack(_picker_items)

    _message_html = ""
    if person_message:
        _message_html = (
            f"<div class='cc-helper' style='margin-top:12px;'>{html.escape(person_message)}</div>"
        )

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Type Your Name &amp; Pick Your Project</div>
          <div style="margin-top:12px;">{_picker}</div>
          {_message_html}
          {_event_html}
        </div>
        """
    )
    return


@app.cell
def _(ambassador_first_name, completed_rows, html, mo, mood, todo_rows):
    # Same gradient-banner idea as the "Good Evening" greeting at the top of
    # the page, just smaller, so this card visually matches it once an
    # ambassador is picked.
    _total = len(todo_rows) + len(completed_rows)
    if ambassador_first_name:
        _banner_mood = mood
        _title = f"{html.escape(ambassador_first_name)}&rsquo;s tasks to do"
    else:
        _banner_mood = "neutral"
        _title = "Tasks to do"

    # selection="single" lets you click a row to pick it; the next cell
    # reads todo_table.value and shows that task's full details below.
    todo_table = mo.ui.table(
        [{"Task": row[1], "Due": str(row[2])} for row in todo_rows],
        selection="single",
    )

    if todo_rows:
        _body = f"{todo_table}"
    else:
        _body = (
            "<div class='cc-empty'><span class='cc-empty-icon'>✅</span>"
            "Nothing open right now. New tasks will show up here.</div>"
        )

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-subhero cc-subhero--{_banner_mood}">
            <span class="cc-subhero-title">{_title}</span>
            <span class="cc-subhero-chip">{len(todo_rows)}/{_total}</span>
          </div>
          {_body}
        </div>
        """
    )
    return (todo_table,)


@app.cell
def _(mo):
    # run_button (not mo.ui.button), same reason as "Add task to project":
    # a click reliably runs the update cell below exactly once.
    mark_complete = mo.ui.run_button(label="Mark as complete")
    return (mark_complete,)


@app.cell
def _(get_complete_message, html, mark_complete, mo, todo_rows, todo_table):
    # todo_table.value holds the clicked row (the "Task"/"Due" dict shown
    # in the table) once selection="single" lets you pick one; match it
    # back to the full row fetched earlier so we can show its project and
    # assignee too, not just the two columns visible in the table.
    _selected = todo_table.value
    _task = None
    if _selected:
        _picked = _selected[0]
        for _row in todo_rows:
            if _row[1] == _picked["Task"] and str(_row[2]) == _picked["Due"]:
                _task = _row
                break

    if _task is not None:
        _, _description, _due_date, _completed, _project_name, _assignee = _task
        _details_html = (
            f"<strong>{html.escape(_description)}</strong>"
            f"<br>Project: {html.escape(_project_name)}"
            f"<br>Assigned to: {html.escape(_assignee)}"
            f"<br>Due date: {html.escape(str(_due_date))}"
            "<br>Status: To do"
        )
        # Only shown while the clicked task is still "To do". Once it's
        # marked complete, todo_rows no longer contains it, _task becomes
        # None again, and the button disappears on its own.
        _action_html = f"<div style='margin-top:10px;'>{mark_complete}</div>"
    else:
        _details_html = "Click a task above to see its full details."
        _action_html = ""

    _message_html = ""
    if get_complete_message():
        _message_html = (
            f"<div class='cc-helper' style='margin-top:10px;'>{html.escape(get_complete_message())}</div>"
        )

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Task details</div>
          <div class="cc-helper" style="margin-top:10px;">{_details_html}</div>
          {_action_html}
          {_message_html}
        </div>
        """
    )
    return


@app.cell
def _(
    duckdb,
    get_data_version,
    mark_complete,
    set_complete_message,
    set_data_version,
    todo_rows,
    todo_table,
):
    # Re-finds the task_id the same way the details cell above finds the
    # full row, instead of reading it from that cell, because marimo cells
    # can only share variables they explicitly return.
    if mark_complete.value:
        _selected = todo_table.value
        _task_id = None
        if _selected:
            _picked = _selected[0]
            for _row in todo_rows:
                if _row[1] == _picked["Task"] and str(_row[2]) == _picked["Due"]:
                    _task_id = _row[0]
                    break
        if _task_id is not None:
            with duckdb.connect("db/database.duckdb") as _connection:
                _connection.execute(
                    "UPDATE tasks SET completed_date = CURRENT_DATE WHERE task_id = ?",
                    [_task_id],
                )
            set_complete_message("Moved to Tasks completed below.")
            set_data_version(get_data_version() + 1)
    return


@app.cell
def _(ambassador_first_name, completed_rows, html, mo, mood, todo_rows):
    _total = len(todo_rows) + len(completed_rows)
    if ambassador_first_name:
        _banner_mood = mood
        _title = f"{html.escape(ambassador_first_name)}&rsquo;s tasks completed"
    else:
        _banner_mood = "neutral"
        _title = "Tasks completed"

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
          <div class="cc-subhero cc-subhero--{_banner_mood}">
            <span class="cc-subhero-title">{_title}</span>
            <span class="cc-subhero-chip">{len(completed_rows)}/{_total}</span>
          </div>
          {_body}
        </div>
        """
    )
    return


@app.cell
def _(alt, duckdb, get_data_version, get_selected_person_id, project):
    get_data_version()
    _person_id = get_selected_person_id()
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

    # "Rotated" = horizontal bars (status down the side, count along the
    # bottom) instead of vertical ones. tickMinStep=1 + format="d" keeps the
    # count axis showing whole numbers only (no "0.5 tasks" tick marks).
    chart = alt.Chart(
        alt.Data(values=[{"status": row[0], "task_count": row[1]} for row in status_counts])
    ).mark_bar().encode(
        y=alt.Y("status:N", title="Task status"),
        x=alt.X(
            "task_count:Q",
            title="Number of tasks",
            axis=alt.Axis(format="d", tickMinStep=1),
        ),
        color=alt.Color("status:N", legend=None),
    ).properties(height=160)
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
def _(
    completed_rows,
    duckdb,
    get_data_version,
    get_selected_person_id,
    project,
    todo_rows,
):
    # Number check (README section 4). The task cards show how many tasks
    # the selected ambassador has to do and has completed (the "2/3" chips).
    # Those counts come from the SQL join. Here the same two numbers are
    # computed again with a plain Python loop over the raw tasks and
    # project_members rows, with no join, filter or count in SQL.
    get_data_version()
    _person_id = get_selected_person_id()
    _project_id = project.value
    with duckdb.connect("db/database.duckdb", read_only=True) as _connection:
        _all_tasks = _connection.execute(
            "SELECT project_id, assigned_to, completed_date FROM tasks"
        ).fetchall()
        _members = _connection.execute(
            "SELECT person_id, project_id FROM project_members"
        ).fetchall()

    loop_todo = 0
    loop_done = 0
    for _task_project, _assignee, _completed_date in _all_tasks:
        if (
            _assignee == _person_id
            and _task_project == _project_id
            and (_assignee, _task_project) in _members
        ):
            if _completed_date is None:
                loop_todo += 1
            else:
                loop_done += 1

    sql_todo = len(todo_rows)
    sql_done = len(completed_rows)
    agrees = (loop_todo, loop_done) == (sql_todo, sql_done)
    return agrees, loop_done, loop_todo, sql_done, sql_todo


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
def _(audience, city, generate, json, os, requests, set_ai_result, theme):
    # ai_ideas/ai_organizations hold the AI's actual answer (as plain lists
    # of strings), and ai_message holds a placeholder/error string instead,
    # for whenever there is nothing to show yet. They are saved with
    # set_ai_result only after a click, so a re-run without a click (for
    # example after a task is added) leaves the last answer on screen.
    ai_ideas = []
    ai_organizations = []
    ai_message = ""
    if generate.value:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            ai_message = "Add OPENROUTER_API_KEY to `.env` and restart the app before using AI."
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
                        "model": "deepseek/deepseek-v4.1-flash-1017",
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                    },
                    timeout=30,
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                ai_ideas = [str(idea) for idea in parsed["ideas"]]
                ai_organizations = [str(org) for org in parsed["organizations"]]
            except Exception as error:
                ai_message = f"AI request failed: {type(error).__name__}: {error}"
        set_ai_result(
            {"ideas": ai_ideas, "organizations": ai_organizations, "message": ai_message}
        )
    return


@app.cell
def _(get_ai_result, mo):
    # Going further: the plan said ambassadors could turn the AI ideas they
    # choose into assigned tasks. Every idea, and a "Research ..." task for
    # every organization, is offered in this dropdown.
    _ai = get_ai_result()
    _choices = list(_ai["ideas"]) + [f"Research {org}" for org in _ai["organizations"]]
    # Task descriptions are kept short enough to read in the task table.
    _choices = [choice[:200] for choice in _choices]
    idea_choice = mo.ui.dropdown(
        options=_choices,
        value=_choices[0] if _choices else None,
        label="Turn into a task",
    )
    add_idea = mo.ui.run_button(label="Add as my task")
    return add_idea, idea_choice


@app.cell
def _(
    add_idea,
    duckdb,
    get_data_version,
    get_selected_person_id,
    get_selected_project_id,
    idea_choice,
    set_data_version,
    set_idea_message,
):
    # Same pattern as "Add task to project" below: ids come from state, so
    # a data-version bump does not re-run this cell and insert twice.
    _person_id = get_selected_person_id()
    _project_id = get_selected_project_id()
    if add_idea.value:
        if _person_id is None or _project_id is None:
            set_idea_message("Select an ambassador and a project above before adding a task.")
        elif not idea_choice.value:
            set_idea_message("Generate ideas, then pick one to add.")
        else:
            _description = idea_choice.value
            with duckdb.connect("db/database.duckdb") as _connection:
                _next_id = _connection.execute(
                    "SELECT COALESCE(MAX(task_id), 0) + 1 FROM tasks"
                ).fetchone()[0]
                _connection.execute(
                    """
                    INSERT INTO tasks
                    (task_id, project_id, description, assigned_to, due_date, completed_date)
                    VALUES (?, ?, ?, ?, DATE '2027-06-30', NULL)
                    """,
                    [_next_id, _project_id, _description, _person_id],
                )
            set_idea_message(f"Added to your tasks: {_description}")
            set_data_version(get_data_version() + 1)
    return


@app.cell
def _(
    add_idea,
    audience,
    city,
    generate,
    get_ai_result,
    get_idea_message,
    html,
    idea_choice,
    mo,
    theme,
):
    _controls = mo.vstack([mo.hstack([city, audience, theme]), generate])
    _ai = get_ai_result()
    _ideas = _ai["ideas"]
    _organizations = _ai["organizations"]
    _message = _ai["message"]

    if _ideas or _organizations:
        # html.escape on every AI-returned string before it goes into this
        # hand-built HTML, since the AI's text is not trusted input and
        # this is no longer passed through mo.md's own escaping.
        _idea_items = "".join(f"<li>{html.escape(idea)}</li>" for idea in _ideas)
        _org_items = "".join(f"<li>{html.escape(org)}</li>" for org in _organizations)
        _result = f"""
        <div class="cc-subtitle">Promotion ideas</div>
        <ul class="cc-bullet-list">{_idea_items}</ul>
        <div class="cc-subtitle">Organizations to research</div>
        <ul class="cc-bullet-list">{_org_items}</ul>
        <div class="cc-subtitle">Like one? Add it to your tasks</div>
        <div style="margin-top:8px;">{mo.hstack([idea_choice, add_idea], justify="start")}</div>
        <div class="cc-helper" style="margin-top:8px;">Check that an organization is a good fit before you reach out.</div>
        """
        if get_idea_message():
            _result += (
                f"<div class='cc-helper' style='margin-top:8px;'>{html.escape(get_idea_message())}</div>"
            )
    else:
        _result = f"<div class='cc-helper'>{html.escape(_message)}</div>"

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
    get_selected_person_id,
    get_selected_project_id,
    set_data_version,
    set_task_message,
):
    # Read the selected ids from state, not from the search box/dropdown
    # directly. The cells that resolve them are re-run every time
    # get_data_version() changes (including right after this cell's own
    # insert), so reading them here would make this cell re-run itself and
    # insert the same task over and over.
    _person_id = get_selected_person_id()
    _project_id = get_selected_project_id()
    if add_task.value:
        if _person_id is None or _project_id is None:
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
                    [next_id, _project_id, _description, _person_id],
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
          <div class="cc-subtitle">What needs to get done?</div>
          <div style="margin-top:8px;">{mo.hstack([custom_task, add_task])}</div>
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
    get_selected_person_id,
    new_project_category,
    new_project_name,
    new_project_status,
    set_data_version,
    set_new_project_message,
):
    # Same reason as the "add a task" cell above: read the ambassador id
    # from state instead of from the search box directly, so this cell does
    # not get re-run (and insert the same project again) whenever
    # get_data_version() changes.
    _person_id = get_selected_person_id()
    if create_project.value:
        _name = new_project_name.value.strip()
        _category = new_project_category.value
        _status = new_project_status.value.strip()
        if not _name or not _category or not _status:
            set_new_project_message("Enter a name, category, and status before creating a project.")
        elif _person_id is None:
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
                    [_person_id, next_project_id, "Co-Lead"],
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
def _(mo):
    feedback_text = mo.ui.text_area(
        placeholder="Share an event/project idea or any feedback that hasn't been communicated yet...",
        full_width=True,
    )
    return (feedback_text,)


@app.cell
def _(feedback_text, html, mo, quote):
    # A mailto: link, not a real send-from-the-app button: marimo has no
    # built-in email-sending or popup/modal component, so clicking this
    # opens the person's own email app with the message pre-filled instead.
    # quote() (not plain f-string interpolation) makes spaces/newlines/
    # punctuation in the feedback safe to put in a URL's subject/body parts.
    _subject = quote("Corporates Connect feedback")
    _body = quote(feedback_text.value.strip() or "(no message typed)")
    _mailto = f"mailto:corporatesconnectinc@gmail.com?subject={_subject}&body={_body}"

    mo.Html(
        f"""
        <div class="cc-card">
          <div class="cc-card-title">Share an idea or feedback</div>
          <div class="cc-helper">For an event/project idea or feedback that hasn't been communicated yet. Type below, then send it as an email to corporatesconnectinc@gmail.com.</div>
          <div style="margin-top:14px;">{feedback_text}</div>
          <div style="margin-top:14px;">
            <a class="cc-link-button" href="{html.escape(_mailto)}">Email this feedback</a>
          </div>
        </div>
        """
    )
    return


@app.cell
def _(base64, mo):
    # Logos are embedded as base64 data URIs (instead of linking to the
    # image files by path) so they show up the same way locally, when run
    # with `marimo run`, and once deployed to Render.
    with open("assets/corporates-connect-logo.jpg", "rb") as _logo_file:
        _logo_b64 = base64.b64encode(_logo_file.read()).decode("ascii")
    with open("assets/instagram-logo.png", "rb") as _instagram_file:
        _instagram_b64 = base64.b64encode(_instagram_file.read()).decode("ascii")

    mo.Html(
        f"""
        <div class="cc-footer">
          <img class="cc-footer-logo" src="data:image/jpeg;base64,{_logo_b64}" alt="Corporates Connect logo">
          <a class="cc-footer-instagram" href="https://www.instagram.com/corporatesconnect/" target="_blank" rel="noopener noreferrer">
            <img src="data:image/png;base64,{_instagram_b64}" alt="Corporates Connect on Instagram">
          </a>
        </div>
        """
    )
    return


@app.cell
def _(
    agrees,
    before_members,
    before_tasks,
    completed_rows,
    loop_done,
    loop_todo,
    mo,
    sql_done,
    sql_todo,
    todo_rows,
):
    # Grading-only details, tucked into a collapsed accordion so the
    # everyday ambassador view stays clean. The counts above still run on
    # every page load either way — collapsing only hides the text, it
    # doesn't skip the computation.
    _joined_rows = len(todo_rows) + len(completed_rows)
    _content = mo.md(
        f"**Join row counts:** project_members has {before_members} rows; "
        f"tasks has {before_tasks} rows; the task/project/person join currently "
        f"shows {_joined_rows} rows for the selected ambassador and project.\n\n"
        f"**Number check** for the selected ambassador and project: the SQL "
        f"join shows **{sql_todo}** to do and **{sql_done}** completed. A Python "
        f"loop over the raw tasks table counts **{loop_todo}** to do and "
        f"**{loop_done}** completed. They agree: **{agrees}**."
    )
    mo.accordion({"Data check (for grading)": _content})
    return


if __name__ == "__main__":
    app.run()
