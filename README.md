# Game Bug Tracker

A Django application for reporting and tracking bugs across game projects and versions.

## Run locally

From the repository folder, using Python 3.11 or later:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py init_roles
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Open [localhost:8000](http://localhost:8000/). Use Django admin to create users and assign them to the tester, developer, manager or admin group.

## Example workflow

1. A manager creates a project and adds a game version.
2. A tester files a bug with reproduction steps, a priority and an optional deadline.
3. A developer takes the bug and moves it from new to in progress and ready for testing.
4. A manager can close it after verification. The detail page includes comments and change history.

The bug list supports filters and CSV/Excel export. The dashboard summarizes reports by status, priority and project.

## Git history

This timeline was reconstructed from the completed project. Author dates are illustrative.
