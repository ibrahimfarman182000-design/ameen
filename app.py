import streamlit as st
import json
import os
from datetime import datetime
import pandas as pd

# -----------------------------
# File storage setup
# -----------------------------
DATA_PATH = "tasks.json"


def load_tasks():
    """Load tasks from local JSON file."""
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_tasks(tasks):
    """Save tasks to local JSON file."""
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)


# -----------------------------
# Streamlit App
# -----------------------------
st.set_page_config(page_title="Local To-Do List", layout="centered")
st.title("✅ To-Do List (Local JSON)")

if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()

# -----------------------------
# Add Task Form
# -----------------------------
with st.form("add_task"):
    title = st.text_input("Task Title")
    desc = st.text_area("Description")
    priority = st.selectbox("Priority", ["Low", "Medium", "High"])
    due_date = st.date_input("Due Date")
    submitted = st.form_submit_button("Add Task")

    if submitted and title:
        new_task = {
            "id": len(st.session_state.tasks) + 1,
            "title": title,
            "description": desc,
            "priority": priority,
            "due_date": str(due_date),
            "status": "Todo",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        st.session_state.tasks.append(new_task)
        save_tasks(st.session_state.tasks)
        st.success("Task added!")

# -----------------------------
# Task Display & Actions
# -----------------------------
for task in st.session_state.tasks:
    with st.expander(f"{task['title']} - {task['status']}"):
        st.write(f"**Description:** {task['description']}")
        st.write(f"**Priority:** {task['priority']}")
        st.write(f"**Due Date:** {task['due_date']}")

        new_status = st.selectbox(
            "Update Status",
            ["Todo", "In-Progress", "Done"],
            index=["Todo", "In-Progress", "Done"].index(task['status']),
            key=f"status_{task['id']}"
        )
        if new_status != task['status']:
            task['status'] = new_status
            save_tasks(st.session_state.tasks)

        if st.button("Delete Task", key=f"delete_{task['id']}"):
            st.session_state.tasks = [t for t in st.session_state.tasks if t['id'] != task['id']]
            save_tasks(st.session_state.tasks)
            st.success("Task deleted!")

# -----------------------------
# Export CSV Button
# -----------------------------
if st.button("⬇️ Export to CSV"):
    if st.session_state.tasks:
        df = pd.DataFrame(st.session_state.tasks)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name="tasks.csv",
            mime="text/csv"
        )
    else:
        st.warning("No tasks to export.")
