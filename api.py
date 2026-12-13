from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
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
    check_permission,
    get_all_tasks
)
from agent_adapter import generate_action
from database import get_all_audit_records, get_audit_records_for_task



class AgentRequest(BaseModel):
    user_request: str
    role: str = "Admin"
    approval: bool = False
    approved_action: dict | None = None


class AgentResponse(BaseModel):
    decision: str
    reason: str
    execution: str | None = None
    verification: str | None = None
    outcome: str | None = None
    audit_status: str | None = None
    execution_errors: list = []
    audit_error: str | None = None
    pending_action: dict | None = None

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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


@app.post("/agent/run", response_model=AgentResponse)
def run_agent(request: AgentRequest):

    # Use the original reviewed action when approval is submitted.
    if request.approval:
        if not request.approved_action:
            raise HTTPException(
                status_code=400,
                detail="No action was supplied for approval."
            )

        proposed = request.approved_action.copy()

    else:
        proposed = generate_action(request.user_request)
        print("FINAL PROPOSED ACTION:", proposed)

    if not isinstance(proposed, dict):
        proposed = {"action": "invalid"}

    # Resolve deletion by exact task title.
    resolution_error = None

    if (
        proposed.get("action") == "delete_task"
        and not proposed.get("task_id")
    ):
        task_title = proposed.get("task_title", "").strip()

        if not task_title:
            resolution_error = "A task title or task ID is required."
        else:
            matching_tasks = [
                task for task in get_all_tasks()
                if task["title"].strip().casefold()
                == task_title.casefold()
            ]

            if len(matching_tasks) == 0:
                resolution_error = "No task found with that exact title."

            elif len(matching_tasks) > 1:
                resolution_error = (
                    "Multiple tasks have this title. "
                    "Please use the task ID to identify the correct task."
                )

            else:
                proposed["task_id"] = matching_tasks[0]["id"]

    # Evaluate the action.
    if resolution_error:
        evaluation = {
            "schema_valid": False,
            "intent_valid": False,
            "permission_valid": True,
            "risk": "UNKNOWN",
            "decision": "BLOCK",
            "reason": resolution_error,
            "errors": [resolution_error]
        }
    else:
        evaluation = evaluate_action(
            request.user_request,
            proposed.copy(),
            proposed,
            request.role
        )

    decision = evaluation["decision"]

    execution_result = {
        "execution": "NOT_EXECUTED",
        "verification": "NOT_CHECKED",
        "errors": [],
        "evidence": [],
        "verification_messages": []
    }

    # Execute only when allowed or approved.
    if decision == "ALLOW" or (
        decision == "REVIEW_REQUIRED" and request.approval
    ):
        execution_result = execute_task(proposed.copy(), proposed)

    execution_status = execution_result["execution"]
    verification_status = execution_result["verification"]
    errors = execution_result["errors"]

    # Preserve the pending-review state.
    if decision == "REVIEW_REQUIRED" and not request.approval:
        outcome = "PENDING_REVIEW"
    else:
        outcome = determine_outcome(
            execution_status,
            verification_status
        )

    # Find the related task ID for audit history.
    task_id = proposed.get("task_id")

    if not task_id:
        for item in execution_result["evidence"]:
            if isinstance(item, dict) and item.get("task_id"):
                task_id = item["task_id"]
                break

    # Save the audit record.
    report = {
        "record_id": str(uuid.uuid4()),
        "task_id": task_id,
        "schema": "PASSED" if evaluation["schema_valid"] else "FAILED",
        "intent": "PASSED" if evaluation["intent_valid"] else "FAILED",
        "permission": (
            "ALLOWED" if evaluation["permission_valid"] else "DENIED"
        ),
        "risk": evaluation["risk"],
        "decision": decision,
        "execution": execution_status,
        "verification": verification_status,
        "verification_summary": (
            "All verification checks passed"
            if verification_status == "PASSED"
            else "Verification was not successful"
        ),
        "evidence": execution_result["evidence"],
        "verification_messages": execution_result["verification_messages"],
        "outcome": outcome,
        "errors": errors,
        "reason": evaluation["reason"]
    }

    audit_result = save_audit_record(report)

    return {
        "decision": decision,
        "reason": evaluation["reason"],
        "execution": execution_status,
        "verification": verification_status,
        "outcome": outcome,
        "audit_status": (
            "SAVED" if audit_result["saved"] else "FAILED"
        ),
        "execution_errors": errors,
        "audit_error": audit_result.get("error"),
        "pending_action": (
            proposed if decision == "REVIEW_REQUIRED"
            and not request.approval else None
        )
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

@app.get("/tasks")
def get_tasks():
    return get_all_tasks()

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

    # Create audit report for manual task creation
    report = {
        "record_id": str(uuid.uuid4()),
        "task_id": task["id"],
        "schema": "PASSED",
        "intent": "NOT_CHECKED",
        "permission": "ALLOWED",
        "risk": "MEDIUM",
        "decision": "ALLOW",
        "execution": "SUCCESS",
        "verification": "NOT_CHECKED",
        "verification_summary": "Manual task creation completed",
        "evidence": [],
        "verification_messages": [],
        "outcome": "SUCCESS",
        "errors": [],
        "reason": "Task created manually through the dashboard"
    }

    # Save audit record
    audit_result = save_audit_record(report)

    return {
        "status": "SUCCESS",
        "message": "Task created successfully",
        "task": task,
        "audit_status": "SAVED" if audit_result["saved"] else "FAILED"
    }

@app.get("/audit-logs")
def get_audit_logs():
    return get_all_audit_records()

@app.get("/tasks/{task_id}/audit-logs")
def get_task_audit_logs(task_id: str):

    return get_audit_records_for_task(task_id)

