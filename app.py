from flask import Flask, render_template, request, jsonify
from agent import interpret_command
from task_manager import (
    add_task,
    list_tasks,
    delete_task_by_id,
    delete_task_by_name
)
import json
import re

app = Flask(__name__)

# -----------------------------
# In-memory plan storage
# -----------------------------
last_plan = None
last_goal = None


# -----------------------------
# Safe JSON extraction
# -----------------------------
def safe_parse_json(text):
    if not text:
        return None

    text = text.strip()
    text = re.sub(r"^```json", "", text)
    text = re.sub(r"^```", "", text)
    text = re.sub(r"```$", "", text)

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None

    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return None


# -----------------------------
# Routes
# -----------------------------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    global last_plan, last_goal

    user_input = request.json.get("message", "").strip()
    # -----------------------------
    # Handle greetings directly
    # -----------------------------
    if user_input.lower() in ["hi", "hello", "hey", "hai"]:
        return jsonify(
            reply=(
                "Hi 👋\n\n"
                "I can help you with:\n"
                "- add tasks\n"
                "- remove tasks\n"
                "- list tasks\n"
                "- create study plans\n\n"
                "Example: 'add task study DBMS'"
            )
        )

    if not user_input:
        return jsonify(reply="Please enter a message.")

    if any(word in user_input.lower() for word in ["plan", "timetable", "schedule"]):
        try:
            ai_response = interpret_command(user_input)
            return jsonify(reply=ai_response)
        except Exception:
            return jsonify(reply="I couldn't generate a plan. Please try again.")

    ai_response = interpret_command(user_input)
    data = safe_parse_json(ai_response)

    print("AI RAW:", ai_response)
    print("PARSED:", data)

    if not data:
        return jsonify(reply="I couldn't understand that. Please rephrase.")

    intent = data.get("intent", "").lower()

    # -----------------------------
    # PLAN GOAL
    # -----------------------------
    if intent == "plan_goal":
        goal = data.get("goal")
        plan = data.get("plan")

        if not goal or not plan:
            return jsonify(reply="I couldn't generate a plan. Please try again.")

        last_goal = goal
        last_plan = plan

        reply_lines = [
            f"Goal: {goal}",
            "",
            "Execution Plan:"
        ]

        for idx, step in enumerate(plan, start=1):
            reply_lines.append(f"{idx}. {step}")

        reply_lines.append("")
        reply_lines.append("Would you like me to convert this plan into tasks?")

        return jsonify(reply="\n".join(reply_lines))

    # -----------------------------
    # CONVERT PLAN → TASKS
    # -----------------------------
    if intent == "convert_plan_to_tasks":
        if not last_plan:
            return jsonify(reply="There is no active plan to convert.")

        added_tasks = []
        for step in last_plan:
            task = add_task(step)
            added_tasks.append(task["title"])

        last_plan = None
        last_goal = None

        reply = "Added tasks:\n" + "\n".join(f"- {t}" for t in added_tasks)
        return jsonify(reply=reply)

    # -----------------------------
    # ADD TASK(S)
    # -----------------------------
    if intent == "add_task":
        added_tasks = []

        if "tasks" in data and isinstance(data["tasks"], list):
            for item in data["tasks"]:
                title = item.get("task")
                if title:
                    task = add_task(title, item.get("due"))
                    added_tasks.append(task["title"])

        elif "task" in data:
            task = add_task(data["task"], data.get("due"))
            added_tasks.append(task["title"])

        if not added_tasks:
            return jsonify(reply="Please specify at least one task.")

        reply = "Added tasks:\n" + "\n".join(f"- {t}" for t in added_tasks)
        return jsonify(reply=reply)

    # -----------------------------
    # LIST TASKS
    # -----------------------------
    if intent == "list_tasks":
        tasks = list_tasks()
        if not tasks:
            return jsonify(reply="No tasks found.")

        reply = "\n".join(f"{t['id']}. {t['title']}" for t in tasks)
        return jsonify(reply=reply)

    # -----------------------------
    # DELETE TASK(S)
    # -----------------------------

    if intent == "delete_task": 
        removed = []
        if "task_ids" in data and isinstance(data["task_ids"], list):
            for tid in data["task_ids"]:
                if delete_task_by_id(tid):
                    removed.append(f"Task {tid}")

        elif "tasks" in data and isinstance(data["tasks"], list):
            for name in data["tasks"]:
                if delete_task_by_name(name):
                    removed.append(name)

        elif "task_id" in data:
            if delete_task_by_id(data["task_id"]):
                removed.append(f"Task {data['task_id']}")

        elif "task" in data:
            if delete_task_by_name(data["task"]):
                removed.append(data["task"])

        if not removed:
            return jsonify(reply="No matching tasks found.")

        reply = "Removed:\n" + "\n".join(f"- {r}" for r in removed)
        return jsonify(reply=reply)

    # -----------------------------
    # FALLBACK
    # -----------------------------
    return jsonify(
        reply=(
            "I can:\n"
            "- add tasks\n"
            "- remove tasks\n"
            "- list tasks\n"
            "- create step-by-step plans\n\n"
            "Example: 'plan how to prepare for python exam'"
        )
    )


# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)