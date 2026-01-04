import json
import os
from datetime import datetime

TASK_FILE = "tasks.json"

def load_tasks():
    if not os.path.exists(TASK_FILE):
        return []

    try:
        with open(TASK_FILE, "r") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except (json.JSONDecodeError, IOError):
        return []


def save_tasks(tasks):
    """
    Saves tasks and automatically reassigns IDs.
    """
    for index, task in enumerate(tasks, start=1):
        task["id"] = index

    with open(TASK_FILE, "w") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add_task(title, due=None):
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "title": title,
        "due": due,
        "created": datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    return task


def list_tasks():
    return load_tasks()


def delete_task_by_id(task_id):
    tasks = load_tasks()
    updated = [t for t in tasks if t["id"] != task_id]
    if len(updated) == len(tasks):
        return False
    save_tasks(updated)
    return True


def delete_task_by_name(name):
    tasks = load_tasks()
    updated = [t for t in tasks if name.lower() not in t["title"].lower()]
    if len(updated) == len(tasks):
        return False
    save_tasks(updated)
    return True