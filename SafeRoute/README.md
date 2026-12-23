# SafeRoute — Emergency Response & Incident Management System

PES University Hackathon — Problem Statement 16.

## Run
```bash
python SafeRoute.py
```
Uses only Python standard-library modules. No `os`, external packages, database, or JSON storage.

## CSV files
- `incidents.csv` — incident records
- `teams.csv` — response teams and availability
- `assignments.csv` — team-to-incident assignments and timestamps
- `area_report.csv` — generated area-wise report
- `team_report.csv` — generated team-performance report

The three primary CSV files and their headers are created automatically on first run.

## Rules and safeguards
- Incident IDs and team IDs are unique; IDs can be entered manually or generated automatically.
- Incident date/time and severity are validated.
- A team can have only one active assignment at a time; unavailable teams cannot be assigned.
- Multiple teams may be assigned to one incident.
- A team becomes available after its assignment is resolved.
- An incident is resolved only after all its team assignments are resolved.
- Response time is measured from the incident's reported date/time to response start.
- Resolution time is measured from incident report time to resolution.
- Missing response measurements are excluded from averages, not counted as zero.
- Previous CSV records are loaded on startup and saved during operations and exit.
- Reports are exported to CSV.

## Storage-format note
The official problem statement requests CSV for incident details and JSON for team assignments. This repository version intentionally uses CSV for assignments too, following the CSV-only requirement given in the conversation.