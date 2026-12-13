import json
from ollama import chat
import re



def generate_action(user_request):

    try:
        response = chat(
            model="qwen2.5:3b",
            format="json",
            messages=[
                {
                    "role": "system",
                    "content": """
                    Convert user instructions into structured task actions.

                    STRICT RULES:

                    1. Never invent or assume missing information.
                    2. For create_task, title and priority are required.
                    3. For view_task, task_id is required.
                    4. For delete_task, accept either task_id
                       or the exact task_title provided by the user.
                    5. Never invent a task ID or title.
                    6. If required information is missing,
                       return {"action": "invalid"}.
                    7. Do not generate unsupported actions.

                    Supported actions:
                    - create_task: title and priority.
                    - view_task: task_id.
                    - delete_task: task_id or task_title.

                    Allowed priorities: high, medium, low.

                    Return only JSON with these fields:
                    action, title, priority, task_id, task_title.
                    """,
                },
                {"role": "user", "content": user_request},
            ],
        )

        proposed_action = json.loads(response.message.content)
        print("RAW AI ACTION:", proposed_action)

    except Exception as e:
        print("AI Adapter Error:", e)
        return {"action": "invalid"}

    action = proposed_action.get("action")
    user_text = user_request.lower()

    explicit_priorities = ["high", "medium", "low"]

    has_explicit_priority = any(
        priority in user_text.split()
        for priority in explicit_priorities
    )

    if action == "create_task":

        title = proposed_action.get("title")
        priority = proposed_action.get("priority")

        if (
            not title
            or title.lower() not in user_text
            or priority not in explicit_priorities
            or not has_explicit_priority
        ):
            return {"action": "invalid"}

        return {
            "action": "create_task",
            "title": title,
            "priority": priority,
        }

    elif action == "view_task":

        task_id = proposed_action.get("task_id")

        if not task_id or str(task_id).lower() not in user_text:
            return {"action": "invalid"}

        return {
            "action": "view_task",
            "task_id": str(task_id),
        }

    elif action == "delete_task":

        task_id = proposed_action.get("task_id")

        # Extract the title from the user's original request.
        match = re.search(
            r"(?:delete|remove)\s+(?:(?:the\s+)?task\s+)?(.+)",
            user_request,
            re.IGNORECASE
        )

        if match:
            task_title = match.group(1).strip().strip('"\'')

            if task_title:
                return {
                    "action": "delete_task",
                    "task_title": task_title
                }

        # Otherwise, accept an explicitly supplied UUID.
        if task_id:
            try:
                import uuid
                valid_id = str(uuid.UUID(str(task_id)))
            except ValueError:
                return {"action": "invalid"}

            if valid_id.lower() in user_text:
                return {
                    "action": "delete_task",
                    "task_id": valid_id
                }

            return {"action": "invalid"}

    return {"action": "invalid"}
