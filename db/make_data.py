"""Create the synthetic Corporates Connect CSV files."""

import csv
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"


def write_csv(name, fieldnames, rows):
    with open(DATA_DIR / name, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    first_names = ["Avery", "Jordan", "Taylor", "Morgan", "Riley", "Casey", "Quinn", "Alex"]
    last_names = ["Chen", "Patel", "Garcia", "Kim", "Brown", "Nguyen", "Martin", "Lewis"]
    people = []
    for person_id in range(1, 25):
        first = first_names[(person_id - 1) % len(first_names)]
        last = last_names[((person_id - 1) // len(first_names)) % len(last_names)]
        people.append(
            {
                "person_id": person_id,
                "first_name": first,
                "last_name": last,
                "work_email": f"{first.lower()}.{last.lower()}{person_id}@corporatesconnect.org",
                "role": "Founder" if person_id == 1 else ("Co-Lead" if person_id <= 5 else "Ambassador"),
            }
        )
    write_csv(
        "people.csv",
        ["person_id", "first_name", "last_name", "work_email", "role"],
        people,
    )

    projects = [
        {"project_id": 1, "name": "Vancouver Young Professionals Networking Night", "category": "Event", "status": "active"},
        {"project_id": 2, "name": "Toronto Intern Community Mixer", "category": "Event", "status": "active"},
        {"project_id": 3, "name": "Boston Young Professionals Roundtable", "category": "Event", "status": "active"},
        {"project_id": 4, "name": "Ambassador Newsletter", "category": "Project", "status": "active"},
    ]
    write_csv("projects.csv", ["project_id", "name", "category", "status"], projects)

    members = []
    for person_id in range(1, 21):
        project_id = ((person_id - 1) % 4) + 1
        members.append(
            {
                "person_id": person_id,
                "project_id": project_id,
                "role": "Co-Lead" if person_id <= 5 else "Ambassador",
            }
        )
    write_csv(
        "project_members.csv",
        ["person_id", "project_id", "role"],
        members,
    )

    events = [
        {"event_id": 1, "project_id": 1, "name": "Vancouver Networking Night", "city": "Vancouver", "province_or_state": "BC", "country": "CA", "event_date": "2027-04-15"},
        {"event_id": 2, "project_id": 2, "name": "Toronto Intern Community Mixer", "city": "Toronto", "province_or_state": "ON", "country": "CA", "event_date": "2027-05-20"},
        {"event_id": 3, "project_id": 3, "name": "Boston Young Professionals Roundtable", "city": "Boston", "province_or_state": "MA", "country": "US", "event_date": "2027-06-17"},
    ]
    write_csv(
        "events.csv",
        ["event_id", "project_id", "name", "city", "province_or_state", "country", "event_date"],
        events,
    )

    task_descriptions = [
        "Confirm venue",
        "Draft invitation",
        "Create event promotion plan",
        "Contact local business",
        "Prepare attendee signup",
        "Schedule ambassador briefing",
    ]
    tasks = []
    for task_id in range(1, 49):
        project_id = ((task_id - 1) % 4) + 1
        assigned_to = ((task_id - 1) % 20) + 1
        completed = "2027-03-10" if task_id <= 12 and task_id % 3 == 0 else ""
        tasks.append(
            {
                "task_id": task_id,
                "project_id": project_id,
                "description": task_descriptions[(task_id - 1) % len(task_descriptions)],
                "assigned_to": assigned_to,
                "due_date": f"2027-0{3 + ((task_id - 1) % 6)}-{10 + (task_id % 15):02d}",
                "completed_date": completed,
            }
        )
    write_csv(
        "tasks.csv",
        ["task_id", "project_id", "description", "assigned_to", "due_date", "completed_date"],
        tasks,
    )


if __name__ == "__main__":
    main()
    print("Wrote synthetic CSV files")
