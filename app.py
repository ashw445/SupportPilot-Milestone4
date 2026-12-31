"""SupportPilot: AI-powered telecom assistance and ticket operations."""
import json, os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from classifier import classify_complaint
from severity import analyze_severity
from agents import SupportPilot
from jira_service import JiraService
from email_service import EmailService
from database import initialize_database, save_ticket, get_dashboard_stats, get_ticket_by_id, update_ticket_status, search_tickets

BASE=Path(__file__).resolve().parent
load_dotenv(BASE/".env")
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","local-development-change-this")
app.config["MAX_CONTENT_LENGTH"]=1024*1024
initialize_database()
support_pilot=SupportPilot(); jira_service=JiraService(); email_service=EmailService()

def value(key,default=""):
    data=request.get_json(silent=True) or {}
    raw=request.form.get(key, request.args.get(key, data.get(key,default)))
    return raw.strip() if isinstance(raw,str) else default

def jira_priority(p): return {"P1":"Highest","P2":"High","P3":"Medium","P4":"Low"}.get(p,"Low")

@app.get("/")
def home():
    stats=get_dashboard_stats()
    return render_template("index.html",stats=stats,tickets=search_tickets()[:10],jira_configured=jira_service.configured,email_configured=email_service.configured)

@app.post("/classify")
@app.post("/tickets")
def create_ticket():
    complaint=value("complaint")
    if not complaint:return jsonify(success=False,error="Describe the telecom issue before submitting."),400
    if len(complaint)>5000:return jsonify(success=False,error="Complaint must be 5,000 characters or fewer."),400
    classification=classify_complaint(complaint)
    if not classification.get("success"):return jsonify(classification),400
    severity=analyze_severity(complaint)
    workflow=support_pilot.process_ticket(complaint,classification)
    validation=workflow["validation"]; priority=severity["priority"]
    # P1 incidents are never auto-closed, even if the text similarity score is high.
    escalate=workflow["escalation"] or priority=="P1" or classification["requires_human_review"]
    status="Escalated" if escalate else "Resolved"
    email_result={"success":False,"configured":email_service.configured,"message":"No customer email supplied; no email sent."}
    jira_result={"success":False,"configured":jira_service.configured,"message":"Not required for auto-resolved case."}
    steps=workflow["resolution"]["steps"]
    if escalate:
        description=(f"Customer complaint: {complaint}\nService: {value('service_type','Not specified')}\nArea: {value('service_area','Not specified')}\n"
        f"Diagnosis: {workflow['diagnosis']['diagnosis']}\nConfidence: {validation['confidence']}%\n"
        f"Knowledge article: {workflow['retrieval']['article']['title']}\n\nSuggested actions:\n"+ "\n".join(f"{i+1}. {s}" for i,s in enumerate(steps)))
        jira_result=jira_service.create_ticket(f"[{priority}] Telecom assistance: {workflow['diagnosis']['category']}",description,jira_priority(priority))
    else:
        recipient=value("customer_email")
        if recipient:
            body=workflow["resolution"]["response"]+"\n\n"+ "\n".join(f"{i+1}. {s}" for i,s in enumerate(steps))+f"\n\nTicket reference: pending\nResolution confidence: {validation['confidence']}%"
            email_result=email_service.send_email(recipient,"Your telecom support request - SupportPilot",body)
    ticket_data={**classification,"severity":severity["severity"],"priority":priority,"ticket_status":status,
    "workflow_confidence":validation["confidence"],"workflow_status":validation["status"],
    "diagnosis":workflow["diagnosis"]["diagnosis"],"knowledge_article":workflow["retrieval"]["article"]["title"],
    "resolution_steps":json.dumps(steps),"jira_key":jira_result.get("ticket_id"),"jira_url":jira_result.get("url"),
    "jira_message":jira_result.get("message"),"email_status":"Sent" if email_result.get("success") else "Not sent",
    "email_message":email_result.get("message"),"customer_name":value("customer_name"),"customer_email":value("customer_email"),
    "phone_number":value("phone_number"),"service_type":value("service_type","Not specified"),
    "account_reference":value("account_reference"),"service_area":value("service_area"),"channel":value("channel","Web")}
    ticket_id=save_ticket(ticket_data)
    result={"success":True,"ticket_id":ticket_id,"ticket_status":status,"category":classification["category"],
    "classification_confidence":classification["confidence"],"severity":severity["severity"],"priority":priority,
    "workflow_confidence":validation["confidence"],"workflow_status":validation["status"],"diagnosis":workflow["diagnosis"],
    "article":workflow["retrieval"]["article"],"retrieval_similarity":round(workflow["retrieval"]["similarity"]*100,2),
    "resolution":workflow["resolution"],"jira":jira_result,"email":email_result,"activity":workflow["activity"]}
    if request.is_json:return jsonify(result),201
    return redirect(url_for("ticket_detail",ticket_id=ticket_id))

@app.get("/tickets")
def tickets():
    rows=search_tickets(value("q"),value("status"),value("category"))
    return render_template("tickets.html",tickets=rows,q=value("q"),status=value("status"),category=value("category"))

@app.get("/ticket/<int:ticket_id>")
def ticket_detail(ticket_id):
    ticket=get_ticket_by_id(ticket_id)
    if not ticket:return "Ticket not found",404
    try:ticket["resolution_steps_list"]=json.loads(ticket.get("resolution_steps") or "[]")
    except (ValueError,TypeError):ticket["resolution_steps_list"]=[]
    return render_template("ticket_details.html",ticket=ticket)

@app.post("/ticket/<int:ticket_id>/status")
def change_status(ticket_id):
    status=value("ticket_status")
    if not update_ticket_status(ticket_id,status):return jsonify(success=False,error="Invalid status or ticket not found."),400
    return redirect(url_for("ticket_detail",ticket_id=ticket_id))

@app.get("/analytics")
def analytics(): return render_template("analytics.html",stats=get_dashboard_stats())

@app.get("/api/analytics")
@app.get("/dashboard-stats")
def analytics_api(): return jsonify(get_dashboard_stats())

@app.get("/health")
def health(): return jsonify(status="ok",application="SupportPilot Telecom Assistance",agents=5,milestone=4,threshold_percent=70)

@app.errorhandler(404)
def not_found(error): return render_template("error.html",code=404,message="The requested support page was not found."),404
@app.errorhandler(500)
def server_error(error): return render_template("error.html",code=500,message="An unexpected error occurred. Please retry or contact support."),500

if __name__=="__main__": app.run(host="127.0.0.1",port=int(os.getenv("PORT","5000")),debug=os.getenv("FLASK_DEBUG","false").lower()=="true")
