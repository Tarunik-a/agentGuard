
const API_BASE_URL = "http://localhost:8000";

export async function createTask(title, priority) {
  const response = await fetch(`${API_BASE_URL}/tasks`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      title,
      priority,
      role: "Admin",
    }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Failed to create task");
  }

  return data;
}

export async function getAllTasks() {
  const response = await fetch(`${API_BASE_URL}/tasks`);

  if (!response.ok) {
    throw new Error("Failed to fetch tasks");
  }

  return await response.json();
}


export async function runAgent(
  userRequest,
  approval = false,
  approvedAction = null
) {
  const response = await fetch(`${API_BASE_URL}/agent/run`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      user_request: userRequest,
      role: "Admin",
      approval: approval,
      approved_action: approvedAction,
    }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Agent request failed");
  }

  return data;
}

export async function getAuditLogs() {
  const response = await fetch(`${API_BASE_URL}/audit-logs`);

  if (!response.ok) {
    throw new Error("Failed to fetch audit logs");
  }

  return await response.json();
}

export async function getTaskAuditHistory(taskId) {
  const response = await fetch(
    `${API_BASE_URL}/tasks/${taskId}/audit-logs`
  );

  if (!response.ok) {
    throw new Error("Failed to fetch task audit history");
  }

  const data = await response.json();

  return data;
}