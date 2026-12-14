# Corporates Connect Project Manager
## The Plan

Who will use it: I will use this app as the founder of Corporates Connect to assign event and project tasks to ambassadors and event co-leads. This will keep event and project progress in one place, easy for everyone to track what needs to be done. I will ask one or more past ambassadors who are not in this course to try it.

What they choose or type, and what they see: When an ambassador or co-lead opens the app, they can choose "Tasks to Do" and select an event or project they’re assigned to. If they’re assigned to only one, the app can take them directly to it. They can see tasks to do and tasks completed, including additional details, due dates, and progress. When first opening the app, ambassadors should select their name so the app knows whose tasks to show.

Which table holds real data, and where it comes from: A Python script will load public holiday data for Canada and the United States from the Nager.Date API into a public_holidays table. The data includes each holiday’s date, name, country, and applicable province or state. For example, the script can request Canadian holidays from https://nagerholidays.com/api/v4/Holidays/CA/2027 and U.S. holidays from https://nagerholidays.com/api/v4/Holidays/US/2027. The app can flag event dates that overlap a public holiday.

Which tables the answer comes from, and how they connect: The task list will use tasks, projects, and people. The query will connect tasks to projects using project_id, and connect each task’s assignee_id to people.person_id. It will use project_members to show the person’s role on the project and events to show event details. For event projects, it will compare the event date with public_holidays.

What the AI step does for the user: The AI step will help ambassadors promote an event. They can provide the event’s city, target audience, and theme to get promotion ideas and a starter list of local businesses or organizations to research and contact about promoting the event to young professionals and interns. Ambassadors can turn ideas they choose into assigned tasks and check that each business is a good fit before reaching out.

### Where the real data comes from

The `public_holidays` table is loaded by [`db/get_holidays.py`](./db/get_holidays.py) from the Nager.Date public-holiday API:
<https://date.nager.at/api/v3/PublicHolidays/2027/CA> and
<https://date.nager.at/api/v3/PublicHolidays/2027/US>.
First downloaded 2026-12-08, and downloaded again every time `db/build.py` runs. If the API can't be reached, the build keeps the copy committed in `db/data/public_holidays.csv`.

## How to use it

**Product:** <https://corporates-connect-inc.onrender.com/>

If the link above does not load, run it from this repository instead with `uv run marimo run app.py --port 8080`.

**Repo:** https://github.com/rtidball1/corporates-connect-inc

This is for a Corporates Connect ambassador or co-lead. Type your name (for example, Taylor Chen) and pick your project to see your tasks to do, your completed tasks, and your event's date, along with any public holiday within a week of it. Click a task to see its details and mark it complete. Enter the event's city, audience, and theme to get promotion ideas and organizations to research, then add the ones you like to your own tasks.

**Walkthrough video:** <https://babson.webex.com/babson/ldr.php?RCID=12415f8cab9f3d5555e3ea77b236fdac>

## The person who tried it

Jessica, a past ambassador and event attendee, tried the app as if she were an ambassador working on another event. Since the people in the database are placeholder names, she typed "Chen" and picked Avery from the suggestions to stand in for herself, then looked through her tasks to do. She asked: "How do you get the tasks to show up in the completed section?" She wanted an option to check off a task herself, not just see it appear in "to do" or "completed" with no way to move it. In response, I added a "Mark as complete" button to the task details card: click a to-do task to select it, then click the button, and the task's `completed_date` is set in the database, moving it from "Tasks to do" to "Tasks completed" right away.

## How I know these numbers are right

The task cards show how many tasks the selected ambassador has to do and has completed (the chip in the corner, such as `2/3`). Those counts come from the SQL join. The check in [app.py](./app.py#L662-L703) computes the same two numbers again in Python: it reads the raw `tasks` and `project_members` rows with no join or filter in SQL, loops over every task, and counts the ones assigned to the selected person on the selected project, where that person is a member of the project, split by whether `completed_date` is empty. It then compares those counts with the SQL join's.

The result appears at the bottom of the page under **Data check (for grading)**. For Taylor Chen on the Boston Young Professionals Roundtable, the SQL join shows 2 to do and 1 completed, the loop counts 2 and 1, and the cell shows `They agree: True`. The check runs again after every change, so it still agrees after a task is added or marked complete.

## Your SQL join and your AI step

**The join**, in [app.py](./app.py#L321-L338): connects `tasks.project_id` to `projects.project_id`, `tasks.assigned_to` to `people.person_id`, and `project_members` to confirm the person belongs to the project. Before the join, `project_members` has 20 rows and `tasks` has 48 rows; the result is filtered to one person and one project. A second join, in [app.py](./app.py#L352-L366), connects `events` to `public_holidays` on country, province or state, and a date within 7 days of the event.

**Why the join:** An ambassador should only see their own work. Joining tasks to people and projects gives each task a name and a project, and joining `project_members` makes sure a task only shows up for someone who actually belongs to that project.

**The AI step**, in [app.py](./app.py#L725-L770): sends the city's name, target audience, and theme to OpenRouter and asks for three promotion ideas and three organizations to research. It uses the key from `OPENROUTER_API_KEY`, never from committed source.

**Why the AI step:** When I started Corporates Connect, I spent hours figuring out which local groups to contact for each new city. New ambassadors face the same blank page. The AI step gives them three promotion ideas and three organizations to research in seconds. They still check that each organization is a good fit before reaching out, but they no longer start from nothing.

## The verification question

When I picked a name from the "Did you mean one of these?" list, typed a task under "What needs to get done?" in the "Add a task to this project" card, and clicked "Add task to project," it looked like it didn't work and the whole screen cleared: the ambassador name went blank and the project list went empty. The agent's code recalculated the selected person from scratch every time the cell re-ran. Since the typed text wasn't an exact match, it came back empty and overwrote my pick. We changed it to keep the current selection unless the typed name really changed. I checked it by typing "Chen", picking Avery, adding a task, and confirming the name, project and new task all stayed on screen. See [commit 0789b44](https://github.com/rtidball1/corporates-connect-inc/commit/0789b44).

## Going further

**AI ideas become tasks.** Under the promotion ideas, an ambassador can pick any idea, or "Research <organization>", and click **Add as my task** ([app.py](./app.py#L773-L827)). It is inserted into `tasks` for that ambassador and project and shows up in their task list right away. The AI's answer is kept in `mo.state`, so the ideas stay on screen after one is added instead of disappearing when the page refreshes its data. This completes the last step of my plan: "Ambassadors can turn ideas they choose into assigned tasks."

**Holidays near the event, not just on it.** None of our event dates is a holiday, so checking only for an exact match never showed the real data. The event card now lists any public holiday within a week of the event, for the event's own country and province or state. It shows Victoria Day four days after the Toronto mixer and Juneteenth the day after the Boston roundtable, which matter for attendance and promotion timing. Matching on the province also fixed a bug where a holiday in one province (for example, Quebec's National Holiday) would have been flagged for an event in another province.

**The app writes to the database.** The "Add a task to this project", "Add as my task", "Mark as complete" and "Create a new event/project" controls insert or update rows in `tasks`, `projects` and `project_members`. The task list, chart and number check update immediately, because every change bumps a shared `get_data_version()` counter that the display cells depend on. One limit: on Render's free plan the database file is rebuilt from the committed CSVs on every deploy and restart, so changes made on the live link are not kept for good. Keeping them would need a hosted database.

**The real data stays current.** `db/build.py` downloads `public_holidays` again from the Nager.Date API on every build, instead of keeping a one-time snapshot. If the API is down, the build falls back to the committed CSV, so a bad moment at the API can't break a Render deploy.
