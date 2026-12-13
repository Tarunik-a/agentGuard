import { useEffect, useState } from "react";
import { createTask, getAllTasks, runAgent,getAuditLogs,getTaskAuditHistory} from "./api";
import "./App.css";

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState("medium");
  const [taskMessage, setTaskMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState([]);
  const [taskSearch, setTaskSearch] = useState("");
  const [tasksLoading, setTasksLoading] = useState(true);
  const [tasksError, setTasksError] = useState("");
  const [agentRequest, setAgentRequest] = useState("");
  const [agentResult, setAgentResult] = useState(null);
  const [agentLoading, setAgentLoading] = useState(false);
  const [agentError, setAgentError] = useState("");
  const [auditLogs, setAuditLogs] = useState([]);
  const [auditSearch, setAuditSearch] = useState("");
  const [auditLoading, setAuditLoading] = useState(true);
  const [auditError, setAuditError] = useState("");
  const [activeSection, setActiveSection] = useState("dashboard");
  const [managementOpen, setManagementOpen] = useState(true);
  const [managementTab, setManagementTab] = useState("tasks");
  const [refreshing, setRefreshing] = useState(false);
  const [taskSort, setTaskSort] = useState("newest");
  const [auditSort, setAuditSort] = useState("newest");
  const [selectedTaskHistory, setSelectedTaskHistory] = useState([]);
  const [historyTask, setHistoryTask] = useState(null);
  console.log("HISTORY TASK STATE:", historyTask);
  console.log("Current selectedTaskHistory:", selectedTaskHistory);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  useEffect(() => {
    fetch("http://localhost:8000/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend unavailable");
        }
        return response.json();
      })
      .then((data) => {
        setBackendStatus(data.status);
      })
      .catch(() => {
        setBackendStatus("Offline");
      });
  }, []);

  useEffect(() => {
    loadTasks();
  }, []);

  useEffect(() => {
    loadAuditLogs();
  }, []);

  useEffect(() => {
    const sections = document.querySelectorAll(
      "#dashboard, #ai-agent, #management"
    );

    const observer = new IntersectionObserver(
      (entries) => {
        const visibleSections = entries
          .filter((entry) => entry.isIntersecting)
          .sort(
            (a, b) =>
              b.intersectionRatio - a.intersectionRatio
          );

        if (visibleSections.length > 0) {
          const sectionId = visibleSections[0].target.id;

          if (sectionId === "management") {
            setActiveSection(managementTab === "audit" ? "audit-logs" : "tasks");
          } else {
            setActiveSection(sectionId);
          }
        }
      },
      {
        threshold: [0.2, 0.5, 0.8],
      }
    );

    sections.forEach((section) => observer.observe(section));

    return () => observer.disconnect();
  }, [managementTab]);

  async function handleCreateTask(event) {
    event.preventDefault();

    if (!title.trim()) {
      setTaskMessage("Please enter a task title.");
      return;
    }

    setLoading(true);
    setTaskMessage("");

    try {
      const result = await createTask(title, priority);

      setTaskMessage(
        `Task created successfully! ID: ${result.task.id}`
      );
      await loadTasks();
      await loadAuditLogs();
      setTitle("");
      setPriority("medium");
    } catch (error) {
      setTaskMessage(error.message);
    } finally {
      setLoading(false);
    }
  }
  async function loadTasks() {
    try {
      setTasksError("");
      const data = await getAllTasks();
      setTasks(data);
    } catch (error) {
      setTasksError(error.message);
    } finally {
      setTasksLoading(false);
    }
  }

  async function handleViewTaskHistory(task) {
    setHistoryTask(task);
    console.log("History task selected:", task);
    setSelectedTaskHistory([]);
    setHistoryError("");
    setHistoryLoading(true);

    try {
      const auditRecords = await getTaskAuditHistory(task.id);

      console.log("Audit records:", auditRecords);
      console.log("Is array:", Array.isArray(auditRecords));

      setSelectedTaskHistory(auditRecords);
    } catch (error) {
      setHistoryError(error.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  async function loadAuditLogs() {
    try {
      setAuditError("");

      const data = await getAuditLogs();
      setAuditLogs(data);
    } catch (error) {
      setAuditError(error.message);
    } finally {
      setAuditLoading(false);
    }
  }

  async function handleRefresh() {
    setRefreshing(true);

    try {
      await Promise.all([
        loadTasks(),
        loadAuditLogs()
      ]);
    } finally {
      setRefreshing(false);
    }
  }
  async function handleRunAgent(event) {
    event.preventDefault();

    if (!agentRequest.trim()) {
      setAgentError("Please enter an agent request.");
      return;
    }

    setAgentLoading(true);
    setAgentError("");
    setAgentResult(null);

    try {
      const result = await runAgent(agentRequest);
      await loadTasks();
      await loadAuditLogs();
      setAgentResult(result);
    } catch (error) {
      setAgentError(error.message);
    } finally {
      setAgentLoading(false);
    }
  }

  const filteredTasks = tasks
    .filter((task) => {
      const search = taskSearch.toLowerCase();

      return (
        String(task.id).toLowerCase().includes(search) ||
        task.title.toLowerCase().includes(search)
      );
    })
    .sort((a, b) => {
      if (taskSort === "az") {
        return a.title.localeCompare(b.title);
      }

      if (taskSort === "za") {
        return b.title.localeCompare(a.title);
      }

      return 0;
    });
  const filteredAuditLogs = auditLogs
    .filter((log) => {
      const search = auditSearch.toLowerCase();

      return (
        String(log.record_id).toLowerCase().includes(search) ||
        String(log.decision).toLowerCase().includes(search) ||
        String(log.execution).toLowerCase().includes(search) ||
        String(log.verification).toLowerCase().includes(search) ||
        String(log.outcome).toLowerCase().includes(search)
      );
    })
    .sort((a, b) => {
      if (auditSort === "newest") {
        return new Date(b.timestamp).getTime() -
          new Date(a.timestamp).getTime();
      }

      if (auditSort === "oldest") {
        return new Date(a.timestamp).getTime() -
          new Date(b.timestamp).getTime();
      }

      return 0;
    });
  return (
    <div className="app">
      <aside className="sidebar">
        <h2>AgentGuard</h2>

        <nav>
                  
          <a
            href="#dashboard"
            className={activeSection === "dashboard" ? "active" : ""}
          >
            Dashboard
          </a>

          <a
            href="#management"
            onClick={() => {
              setManagementTab("tasks");
              setActiveSection("tasks");
            }}
            className={activeSection === "tasks" ? "active" : ""}
          >
            All Tasks
          </a>

          <a
            href="#management"
            onClick={() => {
              setManagementTab("audit");
              setActiveSection("audit-logs");
            }}
            className={activeSection === "audit-logs" ? "active" : ""}
          >
            Audit Logs
          </a>

          <a
            href="#ai-agent"
            className={activeSection === "ai-agent" ? "active" : ""}
          >
            AI Agent
          </a>
        </nav>
      </aside>

      <main className="main-content">
        <header className="header" id="dashboard">
          <div>
            <h1>Dashboard</h1>
            <p>AI Agent Reliability and Verification</p>
          </div>
            <span className="status">
              Backend: {backendStatus}
            </span>
        </header>

        <section className="overview">
          <div className="stat-card">
            <h3>Total Tasks</h3>
            <p>{tasks.length}</p>
          </div>

          <div className="stat-card">
            <h3>Allowed Actions</h3>
            <p>{auditLogs.filter((log) => log.decision === "ALLOW").length}</p>
          </div>

          <div className="stat-card">
            <h3>Blocked Actions</h3>
            <p>{auditLogs.filter((log) => log.decision === "BLOCK").length}</p>
          </div>

          <div className="stat-card">
            <h3>Pending Reviews</h3>
            <p>{auditLogs.filter((log) => log.outcome === "PENDING_REVIEW").length}</p>
          </div>
        </section>

      


        <section className="content-card" id="ai-agent">
          <div className="agent-heading">
            <div>
              <h2>AI Agent Control Center</h2>
              <p>Submit actions for independent evaluation and verification.</p>
            </div>
            <span className="agent-live-status">● Ready</span>
          </div>

          <form onSubmit={handleRunAgent}>
            <textarea
              className="agent-input"
              value={agentRequest}
              onChange={(event) => setAgentRequest(event.target.value)}
              placeholder="Example: Create a high priority task called Finish assignment"
              rows="4"
              style={{
                width: "100%",
                padding: "12px",
                marginTop: "18px",
                border: "1px solid #cbd5e1",
                borderRadius: "8px",
                resize: "vertical"
              }}
            />

            <button
              type="submit"
              className="agent-submit"
              disabled={agentLoading}
            >
              {agentLoading ? "Processing..." : "Run Agent"}
            </button>
          </form>

          {agentError && (
            <p className="message-error">
              {agentError}
            </p>
          )}

          {agentResult && (
            <div className="agent-result">
              <h3>Evaluation Result</h3>

              <p>
                <strong>Decision: </strong>
                <span
                  className={`decision-badge ${
                    agentResult.decision === "ALLOW"
                      ? "decision-allow"
                      : agentResult.decision === "BLOCK"
                      ? "decision-block"
                      : "decision-review"
                  }`}
                >
                  {agentResult.decision}
                </span>
              </p>

              <div className="agent-result-grid">
                <div className="result-item">
                  <span>Reason</span>
                  <p>{agentResult.reason}</p>
                </div>

                <div className="result-item">
                  <span>Execution</span>
                  <p>{agentResult.execution}</p>
                </div>

                <div className="result-item">
                  <span>Verification</span>
                  <p>{agentResult.verification}</p>
                </div>

                <div className="result-item">
                  <span>Outcome</span>
                  <p>{agentResult.outcome}</p>
                </div>

                <div className="result-item">
                  <span>Audit Status</span>
                  <p>{agentResult.audit_status}</p>
                </div>
              </div>

              {agentResult.decision === "REVIEW_REQUIRED" &&
              agentResult.pending_action && (
                <button
                  onClick={async () => {
                    setAgentLoading(true);
                    setAgentError("");

                    try {
                      const result = await runAgent(agentRequest, true,agentResult.pending_action);
                      console.log("Approval response:", result);
                      console.log("Execution errors:", result.execution_errors);
                      await loadTasks();
                      await loadAuditLogs();
                      setAgentResult(result);
                    } catch (error) {
                      setAgentError(error.message);
                    } finally {
                      setAgentLoading(false);
                    }
                  }}
                  disabled={agentLoading}
                  style={{
                    marginTop: "15px",
                    padding: "11px 20px",
                    background: "#16a34a",
                    color: "white",
                    border: "none",
                    borderRadius: "7px",
                    cursor: "pointer"
                  }}
                >
                  {agentLoading ? "Processing..." : "Approve Action"}
                </button>
              )}

            </div>
          )}

        </section>

        
        <section className="content-card management-panel" id="management">
          <h2>Management</h2>
          <p>Manage tasks and review agent activity.</p>

          <button
            type="button"
            className="refresh-button"
            onClick={handleRefresh}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing..." : "↻ Refresh"}
          </button>

          <div className="management-tabs">
            <button
              type="button"
              className={managementTab === "tasks" ? "active" : ""}
              onClick={() => setManagementTab("tasks")}
            >
              All Tasks
            </button>

            <button
              type="button"
              className={managementTab === "audit" ? "active" : ""}
              onClick={() => setManagementTab("audit")}
            >
              Audit Logs
            </button>
          </div>

          {managementTab === "tasks" && (
            <div className="management-content">
              <h3>Create a New Task</h3>

              <form onSubmit={handleCreateTask} className="task-form">
                <input
                  type="text"
                  value={title}
                  onChange={(event) => setTitle(event.target.value)}
                  placeholder="Enter task title"
                />

                <select
                  value={priority}
                  onChange={(event) => setPriority(event.target.value)}
                >
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>

                <button type="submit" disabled={loading}>
                  {loading ? "Creating..." : "Create Task"}
                </button>
              </form>

              {taskMessage && (
                <p className={taskMessage.includes("successfully") ? "message-success" : "message-error"}>
                  {taskMessage}
                </p>
              )}

              <h3>All Tasks</h3>

              <div className="task-search-container">
                <input
                  type="text"
                  className="task-search"
                  placeholder="Search tasks by title or ID..."
                  value={taskSearch}
                  onChange={(event) => setTaskSearch(event.target.value)}
                />
              </div>


              <select
                className="task-sort"
                value={taskSort}
                onChange={(event) => setTaskSort(event.target.value)}
              >
                <option value="az">Title: A–Z</option>
                <option value="za">Title: Z–A</option>
              </select>

              {tasksLoading && <p>Loading tasks...</p>}
              {tasksError && <p>{tasksError}</p>}

              {!tasksLoading && !tasksError && (
                <div className="task-list">
                  {tasks.length === 0 ? (
                    <p>No tasks found.</p>
                  ) : (
                    <table>
                      <thead>
                        <tr>
                          <th>Task Title</th>
                          <th>Priority</th>
                          <th>Task ID</th>
                          <th>Actions</th>
                        </tr>
                      </thead>

                        <tbody>
                          {filteredTasks.length > 0 ? (
                            filteredTasks.map((task) => (
                              <>
                                <tr key={task.id}>
                                  <td>{task.title}</td>
                                  <td>
                                    <span className={`priority-badge ${task.priority}`}>
                                      {task.priority}
                                    </span>
                                  </td>
                                  <td>{task.id}</td>
                                  <td>
                                    <button
                                      type="button"
                                      onClick={() => handleViewTaskHistory(task)}
                                    >
                                      View Audit History
                                    </button>
                                  </td>
                                </tr>

                                {historyTask?.id === task.id && (
                                  <tr>
                                    <td colSpan="4">
                                      <div className="audit-history-panel">
                                        <h3>Audit History: {task.title}</h3>

                                        <button
                                          type="button"
                                          onClick={() => setHistoryTask(null)}
                                        >
                                          Close History
                                        </button>

                                        {historyLoading && <p>Loading audit history...</p>}

                                        {historyError && (
                                          <p className="message-error">{historyError}</p>
                                        )}

                                        {!historyLoading && !historyError && (
                                          selectedTaskHistory.length > 0 ? (
                                            <table>
                                              <thead>
                                                <tr>
                                                  <th>Record ID</th>
                                                  <th>Decision</th>
                                                  <th>Execution</th>
                                                  <th>Verification</th>
                                                  <th>Outcome</th>
                                                  <th>Timestamp</th>
                                                </tr>
                                              </thead>
                                              <tbody>
                                                {selectedTaskHistory.map((record) => (
                                                  <tr key={record.record_id}>
                                                    <td>{record.record_id}</td>
                                                    <td>{record.decision}</td>
                                                    <td>{record.execution}</td>
                                                    <td>{record.verification}</td>
                                                    <td>{record.outcome}</td>
                                                    <td>{record.timestamp}</td>
                                                  </tr>
                                                ))}
                                              </tbody>
                                            </table>
                                          ) : (
                                            <p>No audit history found for this task.</p>
                                          )
                                        )}
                                      </div>
                                    </td>
                                  </tr>
                                )}
                              </>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="4" className="empty-tasks">
                                No matching tasks found.
                              </td>
                            </tr>
                          )}
                        </tbody>
                      
                    </table>
                  )}
                </div>
              )}
              
            </div>
          )}


          {managementTab === "audit" && (
            <div className="management-content">
              <h3>Audit Logs</h3>
              <div className="task-search-container">
                <input
                  type="text"
                  className="task-search"
                  placeholder="Search by record ID, decision, execution or outcome..."
                  value={auditSearch}
                  onChange={(event) => setAuditSearch(event.target.value)}
                />
              </div>
              <select
                className="task-sort"
                value={auditSort}
                onChange={(event) => setAuditSort(event.target.value)}
              >
                <option value="newest">Newest First</option>
                <option value="oldest">Oldest First</option>
              </select>

              {auditLoading && <p>Loading audit logs...</p>}
              {auditError && <p>{auditError}</p>}

              {!auditLoading && !auditError && (
                <div className="table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>Record ID</th>
                        <th>Decision</th>
                        <th>Execution</th>
                        <th>Verification</th>
                        <th>Outcome</th>
                        <th>Timestamp</th>
                      </tr>
                    </thead>

                    <tbody>
                      {filteredAuditLogs.length > 0 ? (
                        filteredAuditLogs.map((log) => (
                          <tr key={log.record_id}>
                            <td>{log.record_id}</td>
                            <td>{log.decision}</td>
                            <td>{log.execution}</td>
                            <td>{log.verification}</td>
                            <td>{log.outcome}</td>
                            <td>
                              {log.timestamp
                                ? new Date(log.timestamp).toLocaleString()
                                : "N/A"}
                            </td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="6" className="empty-tasks">
                            No matching audit records found.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>

                  {auditLogs.length === 0 && <p>No audit records found.</p>}
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    
    
    
    </div>
  );
}

export default App;
