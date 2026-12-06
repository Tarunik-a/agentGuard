from fastapi import FastAPI,HTTPException
import uuid

from pydantic import BaseModel

from agentguard import (
    evaluate_action,
    execute_task,
    determine_outcome,
    save_audit_record,
    view_task,
    create_task,
    delete_task,
    check_permission
)
from agent_adapter import generate_action



class AgentRequest(BaseModel):
    user_request: str
    role: str = "Admin"
    approval: bool = False

class AgentResponse(BaseModel):
    decision: str
    reason: str
    execution: str | None = None
    verification: str | None = None
    outcome: str | None = None
    audit_status: str | None = None
    execution_errors: list = []
    audit_error: str | None = None

from typing import Literal
class TaskCreateRequest(BaseModel):
    title: str
    priority: Literal["high", "medium", "low"]
    role: str = "Admin"

app = FastAPI(
    title="AgentGuard API",
    description="REST API for AI Agent Reliability and Verification",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to AgentGuard API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

@app.get("/tasks/{task_id}")
def get_task(task_id: str, role: str = "Viewer"):

    if not check_permission(role, "view_task"):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to view tasks"
        )

    task = view_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return {
        "status": "SUCCESS",
        "task": task
    }

@app.delete("/tasks/{task_id}")
def remove_task(
    task_id: str,
    role: str = "Admin",
    approval: bool = False
):

    if not check_permission(role, "delete_task"):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete tasks"
        )

    if not approval:
        raise HTTPException(
            status_code=403,
            detail="Human approval is required for task deletion"
        )

    task = delete_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return {
        "status": "SUCCESS",
        "message": "Task deleted successfully",
        "deleted_task": task
    }

@app.post("/tasks")
def add_task(request: TaskCreateRequest):

    if not check_permission(request.role, "create_task"):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to create tasks"
        )

    task = create_task(
        request.title,
        request.priority
    )

    return {
        "status": "SUCCESS",
        "message": "Task created successfully",
        "task": task
    }

@app.post("/agent/run", response_model=AgentResponse)
def run_agent(request: AgentRequest):

    user_request = request.user_request
    role = request.role

    # Generate AI proposal
    proposed = generate_action(user_request)

    # Reject and audit invalid AI proposals
    if not isinstance(proposed, dict) or proposed.get("action") == "invalid":

        report = {
            "record_id": str(uuid.uuid4()),
            "schema": "FAILED",
            "intent": "NOT_CHECKED",
            "permission": "NOT_CHECKED",
            "risk": "UNKNOWN",
            "decision": "BLOCK",
            "execution": "NOT_EXECUTED",
            "verification": "NOT_CHECKED",
            "verification_summary": "AI proposal was invalid",
            "evidence": [],
            "verification_messages": [],
            "outcome": "NOT_COMPLETED",
            "errors": ["AI generated an invalid proposal"],
            "reason": "AI generated an invalid proposal"
        }

        audit_result = save_audit_record(report)

        return {
            "decision": "BLOCK",
            "reason": report["reason"],
            "audit_status": "SAVED" if audit_result["saved"] else "FAILED",
            "audit_error": audit_result.get("error")
        }

    expected = proposed.copy()

    # Validate through AgentGuard
    evaluation = evaluate_action(
        user_request,
        expected,
        proposed,
        role
    )

    decision = evaluation["decision"]

    # Handle human approval
    if decision == "REVIEW_REQUIRED" and not request.approval:

        report = {
            "record_id": str(uuid.uuid4()),
            "schema": "PASSED",
            "intent": "PASSED",
            "permission": "ALLOWED",
            "risk": evaluation["risk"],
            "decision": "REVIEW_REQUIRED",
            "execution": "NOT_EXECUTED",
            "verification": "NOT_CHECKED",
            "verification_summary": "Waiting for human approval",
            "evidence": [],
            "verification_messages": [],
            "outcome": "PENDING_REVIEW",
            "errors": [],
            "reason": evaluation["reason"]
        }

        audit_result = save_audit_record(report)

        return {
            "decision": decision,
            "reason": report["reason"],
            "proposed_action": proposed,
            "message": "Human approval required",
            "audit_status": "SAVED" if audit_result["saved"] else "FAILED",
            "audit_error": audit_result.get("error")
        }

    execution_result = {
        "execution": "NOT_EXECUTED",
        "verification": "NOT_CHECKED",
        "errors": [],
        "evidence": [],
        "verification_messages": []
    }

    # Execute only approved actions
    if decision == "ALLOW" or (
        decision == "REVIEW_REQUIRED" and request.approval
    ):
        execution_result = execute_task(expected, proposed)

    execution = execution_result["execution"]
    verification = execution_result["verification"]

    # Build audit report
    report = {
        "record_id": str(uuid.uuid4()),
        "schema": "PASSED" if evaluation["schema_valid"] else "FAILED",
        "intent": "PASSED" if evaluation["intent_valid"] else "FAILED",
        "permission": (
            "ALLOWED" if evaluation["permission_valid"] else "DENIED"
        ),
        "risk": evaluation["risk"],
        "decision": decision,
        "execution": execution,
        "verification": verification,
        "verification_summary": (
            "All verification checks passed"
            if verification == "PASSED"
            else "Verification was not successful"
        ),
        "evidence": execution_result["evidence"],
        "verification_messages": execution_result["verification_messages"],
        "outcome": determine_outcome(execution, verification),
        "errors": evaluation.get("errors", []) + execution_result["errors"],
        "reason": evaluation["reason"]
    }

    # Save audit record
    audit_result = save_audit_record(report)

    return {
        **report,
        "audit_status": "SAVED" if audit_result["saved"] else "FAILED",
        "execution_errors": execution_result["errors"]
    }