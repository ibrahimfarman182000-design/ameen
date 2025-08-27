import streamlit as st
import json
import os
from datetime import datetime, date, timedelta
import pandas as pd
from copy import deepcopy

# =====================================
# Local JSON persistence (no GitHub API)
# =====================================
DATA_PATH = "tasks.json"

STATUS_OPTIONS = ["Todo", "In-Progress", "Done"]
PRIORITY_OPTIONS = ["High", "Medium", "Low"]
STATUS_ORDER = {s: i for i, s in enumerate(STATUS_OPTIONS)}
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
DUE_SOON_DAYS = 3

# -----------------
# Utility functions
# -----------------

def load_tasks():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except Exception:
                return []
    return []


def save_tasks(tasks):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)


def next_id(tasks):
    return (max([t["id"] for t in tasks]) + 1) if tasks else 1


def parse_date(s: str | None):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date() if s else None
    except Exception:
        return None


def badge(text, kind="info"):
    colors = {
        "info": "#e9f2ff",
        "warn": "#fff4e5",
        "danger": "#ffe8e6",
        "ok": "#e6ffed",
    }
    bcolor = colors.get(kind, "#e9f2ff")
    return f"<span style='padding:2px 8px;border-radius:999px;background:{bcolor};font-size:12px;'>" \
           f"{text}</span>"


def human_due_label(d):
    if not d:
        return "—"
    today = date.today()
    if d < today:
        return badge("Overdue", "danger")
    if d <= today + timedelta(days=DUE_SOON_DAYS):
        return badge("Due soon", "warn")
    return ""


# ==============
# Streamlit App
# ==============
st.set_page_config(page_title="Local To‑Do", layout="wide")

# Init state
if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()
if "undo_stack" not in st.session_state:
    st.session_state.undo_stack = []
if "selected" not in st.session_state:
    st.session_state.selected = set()

# Header row
st.title("✅ To‑Do List (Local JSON)")

# -------------
# Quick Add Bar
# -------------
with st.container(border=True):
    st.markdown("**Quick Add**")
    qa1, qa2, qa3, qa4, qa5 = st.columns([2, 3, 1, 1, 1])
    with qa1:
        q_title = st.text_input("Task Title", key="q_title_input")
    with qa2:
        q_desc = st.text_input("Description", key="q_desc_input")
    with qa3:
        q_prio = st.selectbox("Priority", PRIORITY_OPTIONS, index=1, key="q_prio_input")
    with qa4:
        q_due = st.date_input("Due Date", value=date.today(), key="q_due_input")
    with qa5:
        if st.button("Add Task", use_container_width=True, key="q_add_btn"):
            if q_title.strip():
                st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
                st.session_state.tasks.append({
                    "id": next_id(st.session_state.tasks),
                    "title": q_title.strip(),
                    "description": q_desc.strip(),
                    "priority": q_prio,
                    "due_date": str(q_due),
                    "status": "Todo",
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                })
                save_tasks(st.session_state.tasks)
                st.toast("Task added")
            else:
                st.warning("Title is required")

# --------
# Sidebar
# --------
st.sidebar.header("Filters")
search = st.sidebar.text_input("Search")
status_filter = st.sidebar.multiselect("Status", STATUS_OPTIONS, default=STATUS_OPTIONS)
prio_filter = st.sidebar.multiselect("Priority", PRIORITY_OPTIONS, default=PRIORITY_OPTIONS)

sort_field = st.sidebar.selectbox("Sort by", ["created_at", "due_date", "priority", "status", "title"])
sort_asc = st.sidebar.checkbox("Ascending", value=True)

group_view = st.sidebar.toggle("Group by status", value=True)

# ----------------------
# Filtering & Sorting
# ----------------------

def task_passes(tsk):
    if tsk.get("status") not in status_filter:
        return False
    if tsk.get("priority") not in prio_filter:
        return False
    if search:
        q = search.lower()
        if q not in tsk.get("title", "").lower() and q not in tsk.get("description", "").lower():
            return False
    return True

items = [t for t in st.session_state.tasks if task_passes(t)]

# Sorting
if sort_field == "priority":
    items.sort(key=lambda x: PRIORITY_ORDER.get(x.get("priority", "Medium"), 1), reverse=not sort_asc)
elif sort_field == "status":
    items.sort(key=lambda x: STATUS_ORDER.get(x.get("status", "Todo"), 0), reverse=not sort_asc)
elif sort_field == "due_date":
    items.sort(key=lambda x: (parse_date(x.get("due_date")) or date.max), reverse=not sort_asc)
elif sort_field == "created_at":
    items.sort(key=lambda x: datetime.strptime(x.get("created_at", "1970-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S"), reverse=not sort_asc)
else:
    items.sort(key=lambda x: x.get("title", "").lower(), reverse=not sort_asc)

# ----------------------
# Task Renderer helpers
# ----------------------

def render_task(tsk):
    """Render a single task card with actions."""
    is_selected = st.checkbox("", key=f"sel_{tsk['id']}", value=(tsk["id"] in st.session_state.selected))
    if is_selected:
        st.session_state.selected.add(tsk["id"])
    else:
        st.session_state.selected.discard(tsk["id"])

    title = tsk.get("title", "")
    pr = tsk.get("priority", "Medium")
    du = parse_date(tsk.get("due_date"))
    st.markdown(f"### {title}  "+
                f"{badge(pr, 'ok' if pr=='Low' else ('warn' if pr=='Medium' else 'danger'))} " +
                (human_due_label(du) or ""), unsafe_allow_html=True)
    st.caption(f"Created: {tsk.get('created_at','—')} · Status: {tsk.get('status','—')} · Due: {tsk.get('due_date','—')}")
    if tsk.get("description"):
        st.write(tsk.get("description"))

    c1, c2, c3, c4 = st.columns([1, 1, 1, 1])
    with c1:
        if st.button("Mark Done", key=f"done_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            tsk["status"] = "Done"
            save_tasks(st.session_state.tasks)
    with c2:
        if st.button("Duplicate", key=f"dup_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            cp = deepcopy(tsk)
            cp["id"] = next_id(st.session_state.tasks)
            cp["status"] = "Todo"
            cp["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.tasks.append(cp)
            save_tasks(st.session_state.tasks)
    with c3:
        if st.button("Delete", key=f"del_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            st.session_state.tasks = [x for x in st.session_state.tasks if x["id"] != tsk["id"]]
            save_tasks(st.session_state.tasks)


# ----------------------
# Main content area
# ----------------------
if not items:
    st.info("No tasks match your filters.")
else:
    if group_view:
        st.subheader("Grouped by status")
        cols = st.columns(3)
        groups = {s: [i for i in items if i.get("status") == s] for s in STATUS_OPTIONS}
        for idx, s in enumerate(STATUS_OPTIONS):
            with cols[idx]:
                st.markdown(f"#### {s} ({len(groups[s])})")
                for it in groups[s]:
                    with st.container(border=True):
                        render_task(it)
    else:
        # list view
        for it in items:
            with st.container(border=True):
                render_task(it)

    st.markdown("---")
    # Print-friendly table
    if st.checkbox("Print-friendly table"):
        tbl = pd.DataFrame(items)[["id", "title", "description", "status", "priority", "due_date", "created_at"]]
        st.dataframe(tbl, use_container_width=True, hide_index=True)
