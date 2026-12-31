"""SQLite persistence and reporting for telecom support tickets."""
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import json

DATABASE_PATH = Path(__file__).resolve().parent / "supportpilot.db"
STATUS_MAP = {"open":"Open","in progress":"In Progress","in_progress":"In Progress","resolved":"Resolved","escalated":"Escalated","closed":"Closed"}
def get_connection(db_path=DATABASE_PATH):
    con=sqlite3.connect(db_path,timeout=10); con.row_factory=sqlite3.Row; con.execute("PRAGMA busy_timeout=5000"); return con

def initialize_database(db_path=DATABASE_PATH):
    db_path=Path(db_path); db_path.parent.mkdir(parents=True,exist_ok=True)
    with get_connection(db_path) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY AUTOINCREMENT, complaint TEXT NOT NULL, category TEXT NOT NULL,
        confidence REAL NOT NULL, status TEXT NOT NULL, requires_human_review INTEGER NOT NULL,
        severity TEXT, priority TEXT, ticket_status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL,
        workflow_confidence REAL, workflow_status TEXT, diagnosis TEXT, knowledge_article TEXT,
        resolution_steps TEXT, jira_key TEXT, jira_url TEXT, jira_message TEXT, email_status TEXT, email_message TEXT,
        customer_name TEXT, customer_email TEXT, phone_number TEXT, service_type TEXT, account_reference TEXT,
        service_area TEXT, channel TEXT, sla_due_at TEXT, resolved_at TEXT, updated_at TEXT)""")
        existing={r["name"] for r in con.execute("PRAGMA table_info(tickets)")}
        additions={"customer_name":"TEXT","customer_email":"TEXT","phone_number":"TEXT","service_type":"TEXT","account_reference":"TEXT","service_area":"TEXT","channel":"TEXT","sla_due_at":"TEXT","resolved_at":"TEXT","updated_at":"TEXT"}
        for name,typ in additions.items():
            if name not in existing: con.execute(f"ALTER TABLE tickets ADD COLUMN {name} {typ}")
        con.execute("CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(ticket_status)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_tickets_category ON tickets(category)")

def save_ticket(data,db_path=DATABASE_PATH):
    now=datetime.now(); created=now.strftime("%Y-%m-%d %H:%M:%S")
    priority=data.get("priority","P4"); sla_hours={"P1":1,"P2":4,"P3":24,"P4":72}.get(priority,72)
    due=(now+timedelta(hours=sla_hours)).strftime("%Y-%m-%d %H:%M:%S")
    status=data.get("ticket_status","Open")
    with get_connection(db_path) as con:
        cur=con.execute("""INSERT INTO tickets(complaint,category,confidence,status,requires_human_review,severity,priority,ticket_status,created_at,workflow_confidence,workflow_status,diagnosis,knowledge_article,resolution_steps,jira_key,jira_url,jira_message,email_status,email_message,customer_name,customer_email,phone_number,service_type,account_reference,service_area,channel,sla_due_at,resolved_at,updated_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(
        data["complaint"],data["category"],float(data["confidence"]),data["status"],int(bool(data["requires_human_review"])),
        data.get("severity"),priority,status,created,data.get("workflow_confidence"),data.get("workflow_status"),data.get("diagnosis"),
        data.get("knowledge_article"),data.get("resolution_steps"),data.get("jira_key"),data.get("jira_url"),data.get("jira_message"),
        data.get("email_status"),data.get("email_message"),data.get("customer_name"),data.get("customer_email"),data.get("phone_number"),
        data.get("service_type"),data.get("account_reference"),data.get("service_area"),data.get("channel","Web"),due,
        created if status=="Resolved" else None,created))
        return cur.lastrowid

def normalize_status(value):
    return STATUS_MAP.get(value.strip().lower()) if isinstance(value,str) else None

def get_ticket_by_id(ticket_id,db_path=DATABASE_PATH):
    with get_connection(db_path) as con: row=con.execute("SELECT * FROM tickets WHERE id=?",(ticket_id,)).fetchone()
    return dict(row) if row else None

def update_ticket_status(ticket_id,status,db_path=DATABASE_PATH):
    canonical=normalize_status(status)
    if not canonical:return False
    now=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as con:
        cur=con.execute("UPDATE tickets SET ticket_status=?,updated_at=?,resolved_at=CASE WHEN ?='Resolved' THEN ? ELSE resolved_at END WHERE id=?",(canonical,now,canonical,now,ticket_id))
        return cur.rowcount>0

def search_tickets(query="",status="",category="",db_path=DATABASE_PATH):
    sql="SELECT * FROM tickets WHERE 1=1"; args=[]
    if query: sql+=" AND (CAST(id AS TEXT) LIKE ? OR complaint LIKE ? OR customer_name LIKE ? OR account_reference LIKE ?)"; args += [f"%{query}%"]*4
    if status: sql+=" AND ticket_status=?"; args.append(status)
    if category: sql+=" AND category=?"; args.append(category)
    sql+=" ORDER BY id DESC LIMIT 250"
    with get_connection(db_path) as con: rows=con.execute(sql,args).fetchall()
    return [dict(r) for r in rows]

def get_dashboard_stats(db_path=DATABASE_PATH):
    with get_connection(db_path) as con:
        rows=con.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
    tickets=[dict(r) for r in rows]; now=datetime.now()
    for ticket in tickets:
        due=ticket.get("sla_due_at")
        if not due:
            ticket["sla_status"]="Not set"
        elif ticket["ticket_status"] in ("Resolved","Closed"):
            ticket["sla_status"]="Met" if not ticket.get("resolved_at") or ticket["resolved_at"] <= due else "Breached"
        else:
            ticket["sla_status"]="Breached" if due < now.strftime("%Y-%m-%d %H:%M:%S") else "Active"
    daily_volume=[]
    for offset in range(6,-1,-1):
        day=(now-timedelta(days=offset)).date()
        daily_volume.append({"date":day.strftime("%d %b"),"count":sum((t.get("created_at") or "")[:10]==day.isoformat() for t in tickets)})
    return {"total":len(tickets),"daily_volume":daily_volume,
    "sla_met":sum(t["sla_status"]=="Met" for t in tickets),
    "sla_active":sum(t["sla_status"]=="Active" for t in tickets),
    "open_count":sum(t["ticket_status"]=="Open" for t in tickets),
    "progress_count":sum(t["ticket_status"]=="In Progress" for t in tickets),
    "resolved_count":sum(t["ticket_status"]=="Resolved" for t in tickets),
    "escalated_count":sum(t["ticket_status"]=="Escalated" for t in tickets),
    "critical_tickets":sum(t.get("priority")=="P1" for t in tickets),
    "high_priority_tickets":sum(t.get("priority")=="P2" for t in tickets),
    "auto_classified":sum(not t["requires_human_review"] for t in tickets),
    "human_review":sum(bool(t["requires_human_review"]) for t in tickets),
    "breached_sla":sum(bool(t.get("sla_due_at") and t["ticket_status"] not in ("Resolved","Closed") and t["sla_due_at"]<now.strftime("%Y-%m-%d %H:%M:%S")) for t in tickets),
    "category_counts":_counts(tickets,"category"),"severity_counts":_counts(tickets,"severity"),
    "ticket_status_counts":[{"status":x,"count":sum(t["ticket_status"]==x for t in tickets)} for x in ["Open","In Progress","Resolved","Escalated"]],
    "recent_tickets":tickets[:12]}
def _counts(tickets,key):
    counts={}
    for t in tickets:
        v=t.get(key) or "Unknown"; counts[v]=counts.get(v,0)+1
    return [{"category" if key=="category" else "severity":k,"count":v} for k,v in sorted(counts.items(),key=lambda x:-x[1])]
