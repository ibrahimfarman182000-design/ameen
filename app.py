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

# --------------
# I18N (minimal)
# --------------
I18N = {
    "en": {
        "app_title": "✅ To‑Do List (Local JSON)",
        "quick_add": "Quick add",
        "task_title": "Task Title",
        "description": "Description",
        "priority": "Priority",
        "due_date": "Due Date",
        "add_task": "Add Task",
        "filters": "Filters",
        "search": "Search",
        "status": "Status",
        "sort_by": "Sort by",
        "ascending": "Ascending",
        "group_view": "Group by status",
        "bulk_actions": "Bulk actions",
        "mark_done": "Mark Done",
        "delete": "Delete",
        "duplicate": "Duplicate",
        "export_csv": "Export to CSV",
        "export_json": "Export JSON",
        "import_json": "Import JSON",
        "print_view": "Print-friendly table",
        "edit": "Edit",
        "save": "Save",
        "cancel": "Cancel",
        "status_label": "Update Status",
        "no_tasks": "No tasks match your filters.",
        "due_soon": "Due soon",
        "overdue": "Overdue",
        "created": "Created",
    },
    "ku": {
        "app_title": "✅ لیستی ئەرک (فایلەکانی خۆجێ)",
        "quick_add": "زیادکردنی خێرا",
        "task_title": "ناونیشانی ئەرک",
        "description": "وەسف",
        "priority": "پێشەنگی",
        "due_date": "رێککەوتی تەواوکردن",
        "add_task": "زیاد بکە",
        "filters": "پاڵاوتنەکان",
        "search": "گەڕان",
        "status": "دۆخ",
        "sort_by": "ڕیزکردن بەپێی",
        "ascending": "بەرزبوونەوە",
        "group_view": "دابەشکردن بە دۆخ",
        "bulk_actions": "کردارە گشتییەکان",
        "mark_done": "تەواو بکە",
        "delete": "سڕینەوە",
        "duplicate": "دووبارەکردنەوە",
        "export_csv": "هەناردەی CSV",
        "export_json": "هەناردەی JSON",
        "import_json": "هاوردەی JSON",
        "print_view": "خشتەی چاپ",
        "edit": "دەستکاری",
        "save": "پاشەکەوت",
        "cancel": "هەڵوەشاندنەوە",
        "status_label": "نوێکردنەوەی دۆخ",
        "no_tasks": "هیچ ئەرکێک نەمواندە.",
        "due_soon": "نزیکەدەست",
        "overdue": "دواکەوتوو",
        "created": "دروستکراو",
    },
    "ar": {
        "app_title": "✅ قائمة المهام (ملف محلي)",
        "quick_add": "إضافة سريعة",
        "task_title": "عنوان المهمة",
        "description": "الوصف",
        "priority": "الأولوية",
        "due_date": "تاريخ الاستحقاق",
        "add_task": "إضافة",
        "filters": "عوامل التصفية",
        "search": "بحث",
        "status": "الحالة",
        "sort_by": "ترتيب حسب",
        "ascending": "تصاعدي",
        "group_view": "تجميع حسب الحالة",
        "bulk_actions": "إجراءات مجمعة",
        "mark_done": "تمييز كمكتمل",
        "delete": "حذف",
        "duplicate": "نسخ",
        "export_csv": "تصدير CSV",
        "export_json": "تصدير JSON",
        "import_json": "استيراد JSON",
        "print_view": "عرض للطباعة",
        "edit": "تعديل",
        "save": "حفظ",
        "cancel": "إلغاء",
        "status_label": "تحديث الحالة",
        "no_tasks": "لا توجد مهام مطابقة.",
        "due_soon": "قريب الاستحقاق",
        "overdue": "متأخر",
        "created": "أُنشئ",
    },
}


def t(key):
    lang = st.session_state.get("lang", "en")
    return I18N.get(lang, I18N["en"]).get(key, key)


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
        return badge(t("overdue"), "danger")
    if d <= today + timedelta(days=DUE_SOON_DAYS):
        return badge(t("due_soon"), "warn")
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
if "lang" not in st.session_state:
    st.session_state.lang = "en"

# Header row
left, mid, right = st.columns([0.5, 1, 0.5])
with left:
    st.title(t("app_title"))
with right:
    st.selectbox("Language / زمان / اللغة", ["en", "ku", "ar"], key="lang")

# -------------
# Quick Add Bar
# -------------
with st.container(border=True):
    st.markdown(f"**{t('quick_add')}**")
    qa1, qa2, qa3, qa4, qa5 = st.columns([2, 3, 1, 1, 1])
    with qa1:
        q_title = st.text_input(t("task_title"), key="q_title")
    with qa2:
        q_desc = st.text_input(t("description"), key="q_desc")
    with qa3:
        q_prio = st.selectbox(t("priority"), PRIORITY_OPTIONS, index=1, key="q_prio")
    with qa4:
        q_due = st.date_input(t("due_date"), value=date.today())
    with qa5:
        if st.button(t("add_task"), use_container_width=True):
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
                st.session_state.q_title = ""
                st.session_state.q_desc = ""
                st.toast("Task added")
            else:
                st.warning("Title is required")

# --------
# Sidebar
# --------
st.sidebar.header(t("filters"))
search = st.sidebar.text_input(t("search"))
status_filter = st.sidebar.multiselect(t("status"), STATUS_OPTIONS, default=STATUS_OPTIONS)
prio_filter = st.sidebar.multiselect(t("priority"), PRIORITY_OPTIONS, default=PRIORITY_OPTIONS)
start_date = st.sidebar.date_input("From", value=None)
end_date = st.sidebar.date_input("To", value=None)

sort_field = st.sidebar.selectbox(t("sort_by"), ["created_at", "due_date", "priority", "status", "title"])
sort_asc = st.sidebar.checkbox(t("ascending"), value=True)

group_view = st.sidebar.toggle(t("group_view"), value=True)

st.sidebar.markdown("---")
st.sidebar.subheader(t("bulk_actions"))
col_b1, col_b2, col_b3 = st.sidebar.columns(3)
with col_b1:
    if st.button(t("mark_done")):
        if st.session_state.selected:
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            for tsk in st.session_state.tasks:
                if tsk["id"] in st.session_state.selected:
                    tsk["status"] = "Done"
            save_tasks(st.session_state.tasks)
            st.session_state.selected.clear()
with col_b2:
    if st.button(t("delete")):
        if st.session_state.selected:
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            st.session_state.tasks = [tsk for tsk in st.session_state.tasks if tsk["id"] not in st.session_state.selected]
            save_tasks(st.session_state.tasks)
            st.session_state.selected.clear()
with col_b3:
    if st.button(t("duplicate")):
        if st.session_state.selected:
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            new_items = []
            for tsk in st.session_state.tasks:
                if tsk["id"] in st.session_state.selected:
                    cp = deepcopy(tsk)
                    cp["id"] = next_id(st.session_state.tasks + new_items)
                    cp["status"] = "Todo"
                    new_items.append(cp)
            st.session_state.tasks.extend(new_items)
            save_tasks(st.session_state.tasks)
            st.session_state.selected.clear()

st.sidebar.markdown("---")
if st.sidebar.button("↩️ Undo") and st.session_state.undo_stack:
    st.session_state.tasks = st.session_state.undo_stack.pop()
    save_tasks(st.session_state.tasks)

# Import / Export
st.sidebar.markdown("---")
exp1, exp2 = st.sidebar.columns(2)
with exp1:
    if st.download_button(label=t("export_csv"),
                          data=pd.DataFrame(st.session_state.tasks).to_csv(index=False).encode("utf-8"),
                          file_name="tasks.csv",
                          mime="text/csv"):
        pass
with exp2:
    if st.download_button(label=t("export_json"),
                          data=json.dumps(st.session_state.tasks, indent=2).encode("utf-8"),
                          file_name="tasks.json",
                          mime="application/json"):
        pass

uploaded = st.sidebar.file_uploader(t("import_json"), type=["json"], accept_multiple_files=False)
if uploaded is not None:
    try:
        imported = json.load(uploaded)
        if isinstance(imported, list):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            st.session_state.tasks = imported
            save_tasks(st.session_state.tasks)
            st.sidebar.success("Imported ✓")
        else:
            st.sidebar.error("Invalid JSON format")
    except Exception as e:
        st.sidebar.error(f"Import failed: {e}")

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
    sd = parse_date(tsk.get("due_date"))
    if start_date and sd and sd < start_date:
        return False
    if end_date and sd and sd > end_date:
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
    """Render a single task card with actions and inline edit."""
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
    st.caption(f"{t('created')}: {tsk.get('created_at','—')} · {t('status')}: {tsk.get('status','—')} · {t('due_date')}: {tsk.get('due_date','—')}")
    if tsk.get("description"):
        st.write(tsk.get("description"))

    c1, c2, c3, c4, c5 = st.columns([1, 1, 1, 1, 4])
    with c1:
        if st.button(t("edit"), key=f"edit_{tsk['id']}"):
            st.session_state[f"editing_{tsk['id']}"] = True
    with c2:
        if st.button(t("mark_done"), key=f"done_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            tsk["status"] = "Done"
            save_tasks(st.session_state.tasks)
    with c3:
        if st.button(t("duplicate"), key=f"dup_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            cp = deepcopy(tsk)
            cp["id"] = next_id(st.session_state.tasks)
            cp["status"] = "Todo"
            cp["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.tasks.append(cp)
            save_tasks(st.session_state.tasks)
    with c4:
        if st.button(t("delete"), key=f"del_{tsk['id']}"):
            st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
            st.session_state.tasks = [x for x in st.session_state.tasks if x["id"] != tsk["id"]]
            save_tasks(st.session_state.tasks)

    # Inline Edit
    if st.session_state.get(f"editing_{tsk['id']}"):
        st.divider()
        with st.form(f"edit_form_{tsk['id']}"):
            nt = st.text_input(t("task_title"), value=tsk.get("title", ""))
            nd = st.text_area(t("description"), value=tsk.get("description", ""))
            np = st.selectbox(t("priority"), PRIORITY_OPTIONS, index=PRIORITY_OPTIONS.index(tsk.get("priority", "Medium")))
            ndue = st.date_input(t("due_date"), value=parse_date(tsk.get("due_date")) or date.today())
            ns = st.selectbox(t("status_label"), STATUS_OPTIONS, index=STATUS_OPTIONS.index(tsk.get("status", "Todo")))
            s1, s2 = st.columns(2)
            with s1:
                if st.form_submit_button(t("save")):
                    st.session_state.undo_stack.append(deepcopy(st.session_state.tasks))
                    tsk.update({
                        "title": nt.strip(),
                        "description": nd.strip(),
                        "priority": np,
                        "due_date": str(ndue),
                        "status": ns,
                    })
                    save_tasks(st.session_state.tasks)
                    st.session_state[f"editing_{tsk['id']}"] = False
            with s2:
                if st.form_submit_button(t("cancel")):
                    st.session_state[f"editing_{tsk['id']}"] = False


# ----------------------
# Main content area
# ----------------------
if not items:
    st.info(t("no_tasks"))
else:
    if group_view:
        st.subheader(t("group_view"))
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
    if st.checkbox(t("print_view")):
        tbl = pd.DataFrame(items)[["id", "title", "description", "status", "priority", "due_date", "created_at"]]
        st.dataframe(tbl, use_container_width=True, hide_index=True)
