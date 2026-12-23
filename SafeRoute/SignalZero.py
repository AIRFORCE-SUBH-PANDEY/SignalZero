"""SafeRoute - Emergency Response & Incident Management System.
Python standard library only. All persistent data is stored in CSV files.
Run: python SafeRoute.py
"""
import csv
from collections import Counter
from datetime import datetime

INCIDENTS = "incidents.csv"
TEAMS = "teams.csv"
ASSIGNMENTS = "assignments.csv"
IFIELDS = ["Incident ID","Incident Type","Location","Date","Time","Description","Severity","Status"]
TFIELDS = ["Team ID","Team Name","Specialization","Availability","Active Incident ID","Total Assignments"]
AFIELDS = ["Assignment ID","Incident ID","Team ID","Assigned At","Response Started At","Response Minutes","Resolved At","Resolution Minutes","Assignment Status"]
SEVERITIES = ["Low","Medium","High","Critical"]

def ensure_file(path, fields):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            next(csv.reader(f), None)
    except FileNotFoundError:
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=fields).writeheader()

def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def add(path, fields, row):
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writerow(row)

def required(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field is required.")

def find(rows, field, value):
    return next((r for r in rows if r[field].strip().casefold() == value.strip().casefold()), None)

def new_id(prefix, rows, field):
    nums = []
    for row in rows:
        value = row.get(field, "")
        if value.startswith(prefix) and value[len(prefix):].isdigit():
            nums.append(int(value[len(prefix):]))
    return prefix + str(max(nums, default=0) + 1).zfill(3)

def timestamp():
    return datetime.now().replace(microsecond=0)

def valid_datetime(date, time):
    return datetime.strptime(date + " " + time, "%Y-%m-%d %H:%M")

def choose_severity():
    while True:
        print("Severity:", ", ".join(SEVERITIES))
        value = input("Severity: ").strip().title()
        if value in SEVERITIES:
            return value
        print("Choose Low, Medium, High or Critical.")

def show(rows):
    if not rows:
        print("No records found.")
    for row in rows:
        print("-" * 55)
        for k, v in row.items():
            print(f"{k}: {v if v != '' else 'N/A'}")

def init():
    ensure_file(INCIDENTS, IFIELDS)
    ensure_file(TEAMS, TFIELDS)
    ensure_file(ASSIGNMENTS, AFIELDS)
    incidents, teams, assignments = read(INCIDENTS), read(TEAMS), read(ASSIGNMENTS)
    # Reconcile availability from active assignments after every restart.
    for team in teams:
        active = next((a for a in assignments if a["Team ID"] == team["Team ID"] and a["Assignment Status"] != "Resolved"), None)
        if active:
            team["Availability"], team["Active Incident ID"] = "Unavailable", active["Incident ID"]
        elif team["Availability"] not in ("Available", "Unavailable"):
            team["Availability"], team["Active Incident ID"] = "Available", ""
        else:
            team["Active Incident ID"] = ""
    write(TEAMS, TFIELDS, teams)
    for inc in incidents:
        linked = [a for a in assignments if a["Incident ID"] == inc["Incident ID"]]
        if linked:
            if all(a["Assignment Status"] == "Resolved" for a in linked):
                inc["Status"] = "Resolved"
            elif any(a["Assignment Status"] == "Responding" for a in linked):
                inc["Status"] = "Responding"
            else:
                inc["Status"] = "Assigned"
    write(INCIDENTS, IFIELDS, incidents)

# A. INCIDENT MANAGEMENT
def register_incident():
    rows = read(INCIDENTS)
    iid = input("Incident ID (blank = automatic): ").strip().upper() or new_id("INC", rows, "Incident ID")
    if find(rows, "Incident ID", iid):
        print("Duplicate Incident ID."); return
    typ, loc = required("Incident type: "), required("Location/area: ")
    while True:
        date, time = input("Date YYYY-MM-DD: ").strip(), input("Time HH:MM: ").strip()
        try:
            valid_datetime(date, time); break
        except ValueError:
            print("Invalid date/time.")
    row = {"Incident ID":iid,"Incident Type":typ,"Location":loc,"Date":date,"Time":time,
           "Description":required("Description: "),"Severity":choose_severity(),"Status":"Unresolved"}
    add(INCIDENTS, IFIELDS, row)
    print("Registered:", iid)

def search_incidents():
    rows = read(INCIDENTS)
    print("1. By ID  2. By type")
    choice = input("Choice: ").strip()
    term = required("Search: ").casefold()
    if choice == "1":
        matches = [r for r in rows if r["Incident ID"].casefold() == term]
    elif choice == "2":
        matches = [r for r in rows if term in r["Incident Type"].casefold()]
    else:
        print("Invalid choice."); return
    show(matches)

def update_incident():
    rows = read(INCIDENTS)
    inc = find(rows, "Incident ID", required("Incident ID: "))
    if not inc:
        print("Incident not found."); return
    for field in ["Incident Type","Location","Date","Time","Description","Severity"]:
        value = input(f"{field} [{inc[field]}] (Enter keeps current): ").strip()
        if not value: continue
        if field == "Severity":
            if value.title() not in SEVERITIES:
                print("Invalid severity; unchanged."); continue
            value = value.title()
        if field in ("Date","Time"):
            d = value if field == "Date" else inc["Date"]
            t = value if field == "Time" else inc["Time"]
            try: valid_datetime(d, t)
            except ValueError:
                print("Invalid date/time; unchanged."); continue
        inc[field] = value
    write(INCIDENTS, IFIELDS, rows)
    print("Incident updated.")

def incident_menu():
    while True:
        print("\nA. INCIDENT MANAGEMENT\n1 Register\n2 Display all\n3 Search by ID/type\n4 Update\n5 Filter by severity\n6 Unresolved\n0 Back")
        c = input("Choice: ").strip()
        rows = read(INCIDENTS)
        if c == "1": register_incident()
        elif c == "2": show(rows)
        elif c == "3": search_incidents()
        elif c == "4": update_incident()
        elif c == "5":
            sev = choose_severity(); show([r for r in rows if r["Severity"] == sev])
        elif c == "6": show([r for r in rows if r["Status"] != "Resolved"])
        elif c == "0": return
        else: print("Invalid choice.")

# B. EMERGENCY TEAM MANAGEMENT
def register_team():
    rows = read(TEAMS)
    tid = input("Team ID (blank = automatic): ").strip().upper() or new_id("TEAM", rows, "Team ID")
    if find(rows, "Team ID", tid):
        print("Duplicate Team ID."); return
    print("Initial availability: 1 Available  2 Unavailable")
    av = "Available" if input("Choice: ").strip() == "1" else "Unavailable"
    add(TEAMS, TFIELDS, {"Team ID":tid,"Team Name":required("Team name: "),
        "Specialization":required("Specialization: "),"Availability":av,
        "Active Incident ID":"","Total Assignments":"0"})
    print("Team registered.")

def assign_team():
    incidents, teams, assignments = read(INCIDENTS), read(TEAMS), read(ASSIGNMENTS)
    inc = find(incidents, "Incident ID", required("Incident ID: "))
    team = find(teams, "Team ID", required("Team ID: "))
    if not inc or not team:
        print("Incident or team not found."); return
    if inc["Status"] == "Resolved":
        print("Cannot assign to a resolved incident."); return
    if team["Availability"] != "Available":
        print("Assignment blocked: team unavailable."); return
    aid = new_id("ASG", assignments, "Assignment ID")
    assignments.append({"Assignment ID":aid,"Incident ID":inc["Incident ID"],"Team ID":team["Team ID"],
        "Assigned At":timestamp().isoformat(),"Response Started At":"","Response Minutes":"",
        "Resolved At":"","Resolution Minutes":"","Assignment Status":"Assigned"})
    team["Availability"], team["Active Incident ID"] = "Unavailable", inc["Incident ID"]
    team["Total Assignments"] = str(int(team["Total Assignments"] or 0) + 1)
    inc["Status"] = "Assigned"
    write(ASSIGNMENTS, AFIELDS, assignments); write(TEAMS, TFIELDS, teams); write(INCIDENTS, IFIELDS, incidents)
    print("Assigned", team["Team Name"], "to", inc["Incident ID"])

def update_response():
    incidents, teams, assignments = read(INCIDENTS), read(TEAMS), read(ASSIGNMENTS)
    iid = required("Incident ID: ")
    inc = find(incidents, "Incident ID", iid)
    if not inc:
        print("Incident not found."); return
    active = [a for a in assignments if a["Incident ID"] == inc["Incident ID"] and a["Assignment Status"] != "Resolved"]
    if not active:
        print("No active assignments."); return
    for a in active: print(a["Assignment ID"], "Team", a["Team ID"], a["Assignment Status"])
    aid = input("Assignment ID (blank if only one): ").strip()
    a = find(active, "Assignment ID", aid) if aid else (active[0] if len(active) == 1 else None)
    if not a:
        print("Select a valid Assignment ID."); return
    print("1 Responding  2 Resolved")
    c = input("Choice: ").strip()
    now = timestamp()
    try: reported = valid_datetime(inc["Date"], inc["Time"])
    except ValueError:
        print("Incident report date/time invalid."); return
    if now < reported:
        print("Current time precedes incident report time; correct incident date/time."); return
    if c == "1":
        if a["Assignment Status"] == "Responding":
            print("Already responding."); return
        a["Response Started At"] = now.isoformat()
        a["Response Minutes"] = str(round((now - reported).total_seconds()/60, 2))
        a["Assignment Status"], inc["Status"] = "Responding", "Responding"
    elif c == "2":
        if not a["Response Started At"]:
            a["Response Started At"] = now.isoformat()
            a["Response Minutes"] = str(round((now - reported).total_seconds()/60, 2))
        a["Resolved At"] = now.isoformat()
        a["Resolution Minutes"] = str(round((now - reported).total_seconds()/60, 2))
        a["Assignment Status"] = "Resolved"
        team = find(teams, "Team ID", a["Team ID"])
        if team: team["Availability"], team["Active Incident ID"] = "Available", ""
        linked = [x for x in assignments if x["Incident ID"] == inc["Incident ID"]]
        if all(x["Assignment Status"] == "Resolved" for x in linked):
            inc["Status"] = "Resolved"
        elif any(x["Assignment Status"] == "Responding" for x in linked):
            inc["Status"] = "Responding"
        else: inc["Status"] = "Assigned"
    else:
        print("Invalid choice."); return
    write(ASSIGNMENTS, AFIELDS, assignments); write(TEAMS, TFIELDS, teams); write(INCIDENTS, IFIELDS, incidents)
    print("Status updated.")

def team_menu():
    while True:
        print("\nB. TEAM MANAGEMENT\n1 Register team\n2 Display teams\n3 Assign team\n4 Check availability\n5 Update response status\n0 Back")
        c = input("Choice: ").strip()
        teams = read(TEAMS)
        if c == "1": register_team()
        elif c == "2": show(teams)
        elif c == "3": assign_team()
        elif c == "4":
            t = find(teams, "Team ID", required("Team ID: "))
            if t: show([t])
            else: print("Team not found.")
        elif c == "5": update_response()
        elif c == "0": return
        else: print("Invalid choice.")

# C. ANALYTICS
def analytics():
    incidents, teams, assignments = read(INCIDENTS), read(TEAMS), read(ASSIGNMENTS)
    print("\nC. EMERGENCY ANALYTICS")
    print("Total incidents:", len(incidents))
    for label, field in [("Top 3 incident types","Incident Type"),("Highest-frequency area","Location")]:
        counts = Counter(r[field].strip() or "Unknown" for r in incidents)
        print(label + ":")
        if not counts: print("No data.")
        else:
            limit = 3 if field == "Incident Type" else 1
            for name, count in counts.most_common(limit): print(name, "-", count)
    values = [float(a["Response Minutes"]) for a in assignments if a["Response Minutes"].strip()]
    print("Average response time:", round(sum(values)/len(values),2) if values else "Not available", "minutes" if values else "")
    active = Counter(a["Team ID"] for a in assignments)
    if active:
        best = active.most_common(1)[0][1]
        for tid, count in active.items():
            if count == best:
                t = find(teams, "Team ID", tid)
                print("Most active team:", (t["Team Name"] if t else tid), "-", count, "assignments")
    else: print("Most active team: No assignments")
    resolved = sum(1 for i in incidents if i["Status"] == "Resolved")
    print("Resolution percentage:", round(resolved/len(incidents)*100,2) if incidents else 0, "%")

# D. REPORTS / DATA
def reports():
    incidents, teams, assignments = read(INCIDENTS), read(TEAMS), read(ASSIGNMENTS)
    areas = {}
    for i in incidents:
        key = i["Location"] or "Unknown"
        row = areas.setdefault(key, {"Area":key,"Total Incidents":0,"Resolved":0,"Unresolved":0,"Critical":0})
        row["Total Incidents"] += 1
        row["Resolved" if i["Status"] == "Resolved" else "Unresolved"] += 1
        row["Critical"] += (i["Severity"] == "Critical")
    with open("area_report.csv","w",newline="",encoding="utf-8") as f:
        fields = ["Area","Total Incidents","Resolved","Unresolved","Critical"]
        w = csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(sorted(areas.values(),key=lambda x:-x["Total Incidents"]))
    out = []
    for t in teams:
        aa = [a for a in assignments if a["Team ID"] == t["Team ID"]]
        rv = [float(a["Response Minutes"]) for a in aa if a["Response Minutes"].strip()]
        zv = [float(a["Resolution Minutes"]) for a in aa if a["Resolution Minutes"].strip()]
        out.append({"Team ID":t["Team ID"],"Team Name":t["Team Name"],"Specialization":t["Specialization"],
            "Availability":t["Availability"],"Total Assignments":len(aa),
            "Completed Assignments":sum(a["Assignment Status"]=="Resolved" for a in aa),
            "Average Response Minutes":round(sum(rv)/len(rv),2) if rv else "",
            "Average Resolution Minutes":round(sum(zv)/len(zv),2) if zv else ""})
    with open("team_report.csv","w",newline="",encoding="utf-8") as f:
        fields = ["Team ID","Team Name","Specialization","Availability","Total Assignments","Completed Assignments","Average Response Minutes","Average Resolution Minutes"]
        w = csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(out)
    write(INCIDENTS, IFIELDS, incidents); write(TEAMS, TFIELDS, teams); write(ASSIGNMENTS, AFIELDS, assignments)
    print("Saved incidents.csv, teams.csv, assignments.csv, area_report.csv and team_report.csv.")

def main():
    init()
    while True:
        print("\n========== SAFEROUTE ==========\n1 Incident Management\n2 Emergency Team Management\n3 Emergency Analytics\n4 Reports & Data Management\n0 Save and Exit")
        c = input("Choice: ").strip()
        try:
            if c == "1": incident_menu()
            elif c == "2": team_menu()
            elif c == "3": analytics()
            elif c == "4": reports()
            elif c == "0":
                write(INCIDENTS, IFIELDS, read(INCIDENTS)); write(TEAMS, TFIELDS, read(TEAMS)); write(ASSIGNMENTS, AFIELDS, read(ASSIGNMENTS))
                print("Saved. Goodbye."); break
            else: print("Invalid choice.")
        except (OSError, ValueError, KeyError, csv.Error) as e:
            print("Operation failed:", e)

if __name__ == "__main__":
    main()
