"""Student Management System. Run with:  python -m streamlit run app.py"""
import pandas as pd
import streamlit as st

import db

st.set_page_config(page_title="Student Management System", page_icon="🎓", layout="wide")
db.init()

st.markdown(
    """
    <style>
    .hero{padding:26px 30px;border-radius:18px;margin-bottom:18px;color:#fff;
          background:linear-gradient(120deg,#4f46e5 0%,#2563eb 55%,#06b6d4 100%);}
    .hero h1{margin:0;font-size:2rem;color:#fff;}
    .hero p{margin:6px 0 0;opacity:.92;font-size:1.02rem;}
    div[data-testid="stMetric"]{background:rgba(120,120,160,.10);border:1px solid rgba(120,120,160,.25);
          padding:14px 16px;border-radius:14px;}
    </style>
    <div class="hero"><h1>🎓 Student Management System</h1>
    <p>Add, search, edit and delete student records. Data is stored in a SQLite database.</p></div>
    """,
    unsafe_allow_html=True,
)

# A message saved before st.rerun() so it still shows after the page refreshes.
if "flash" in st.session_state:
    kind, text = st.session_state.pop("flash")
    (st.success if kind == "ok" else st.error)(text)
if "form_v" not in st.session_state:
    st.session_state["form_v"] = 0


def done(ok, msg, refresh=True):
    """Show the result. After a success, reload the page so every tab shows fresh data."""
    if ok and refresh:
        st.session_state["flash"] = ("ok", msg)
        st.rerun()
    (st.success if ok else st.error)(msg)


TABLE_COLS = {"roll_no": "Roll no", "name": "Name", "email": "Email", "phone": "Phone",
              "branch": "Branch", "year": "Year", "cgpa": "CGPA"}


def as_frame(rows):
    if not rows:
        return pd.DataFrame(columns=list(TABLE_COLS.values()))
    return pd.DataFrame(rows)[list(TABLE_COLS)].rename(columns=TABLE_COLS)


tab_dash, tab_list, tab_add, tab_manage = st.tabs(["📊 Dashboard", "📋 All students", "➕ Add student", "✏️ Edit or delete"])

# ---------- Dashboard ----------
with tab_dash:
    s = db.stats()
    if s["total"] == 0:
        st.info("No students yet. Open the Add student tab to add the first one.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Total students", s["total"])
        c2.metric("Average CGPA", s["avg"])
        c3.metric("Top student", s["top"][0], f"CGPA {s['top'][1]}")
        left, right = st.columns(2)
        with left:
            st.subheader("Students per branch")
            st.bar_chart(pd.Series(s["by_branch"], name="Students"))
        with right:
            st.subheader("Students per year")
            st.bar_chart(pd.Series({f"Year {k}": v for k, v in s["by_year"].items()}, name="Students"))

# ---------- All students ----------
with tab_list:
    f1, f2, f3 = st.columns([2, 2, 1])
    search = f1.text_input("Search by name, roll number or email", key="search")
    branch = f2.selectbox("Branch", ["All"] + db.BRANCHES, key="f_branch")
    year = f3.selectbox("Year", ["All"] + db.YEARS, key="f_year")
    rows = db.all_students(search, branch, year)
    st.caption(f"{len(rows)} student(s) found")
    if rows:
        frame = as_frame(rows)
        st.dataframe(frame, hide_index=True)
        st.download_button("Download as CSV", frame.to_csv(index=False).encode("utf-8"),
                           file_name="students.csv", mime="text/csv")
    else:
        st.warning("No students match these filters. Clear the search or choose All.")

# ---------- Add ----------
with tab_add:
    st.subheader("Add a new student")
    v = st.session_state["form_v"]
    with st.form(f"add_form_{v}"):
        a1, a2 = st.columns(2)
        roll = a1.text_input("Roll number", placeholder="IT2309", key=f"roll_{v}")
        name = a2.text_input("Full name", placeholder="Riya Sharma", key=f"name_{v}")
        a3, a4 = st.columns(2)
        email = a3.text_input("Email", placeholder="riya@example.com", key=f"email_{v}")
        phone = a4.text_input("Phone (10 digits)", placeholder="9876543210", key=f"phone_{v}")
        a5, a6, a7 = st.columns([3, 1, 1])
        br = a5.selectbox("Branch", db.BRANCHES, key=f"branch_{v}")
        yr = a6.selectbox("Year", db.YEARS, key=f"year_{v}")
        cg = a7.number_input("CGPA", min_value=0.0, max_value=10.0, value=7.5, step=0.1, key=f"cgpa_{v}")
        submitted = st.form_submit_button("Add student")
    if submitted:
        ok, msg = db.add(roll, name, email, phone, br, yr, cg)
        if ok:
            st.session_state["form_v"] += 1  # new empty form next time
        done(ok, msg)

# ---------- Edit / delete ----------
with tab_manage:
    st.subheader("Edit or delete a student")
    everyone = db.all_students()
    if not everyone:
        st.info("There are no students to edit yet.")
    else:
        by_id = {r["id"]: r for r in everyone}
        if st.session_state.get("pick") not in by_id:
            st.session_state.pop("pick", None)
        sid = st.selectbox("Choose a student", list(by_id), key="pick",
                           format_func=lambda i: f"{by_id[i]['roll_no']} - {by_id[i]['name']}")
        cur = by_id[sid]
        with st.form(f"edit_form_{sid}"):
            e1, e2 = st.columns(2)
            roll2 = e1.text_input("Roll number", value=cur["roll_no"])
            name2 = e2.text_input("Full name", value=cur["name"])
            e3, e4 = st.columns(2)
            email2 = e3.text_input("Email", value=cur["email"])
            phone2 = e4.text_input("Phone (10 digits)", value=cur["phone"])
            e5, e6, e7 = st.columns([3, 1, 1])
            bi = db.BRANCHES.index(cur["branch"]) if cur["branch"] in db.BRANCHES else 0
            yi = db.YEARS.index(cur["year"]) if cur["year"] in db.YEARS else 0
            br2 = e5.selectbox("Branch", db.BRANCHES, index=bi)
            yr2 = e6.selectbox("Year", db.YEARS, index=yi)
            cg2 = e7.number_input("CGPA", min_value=0.0, max_value=10.0, value=float(cur["cgpa"]), step=0.1)
            save = st.form_submit_button("Save changes")
        if save:
            ok, msg = db.update(sid, roll2, name2, email2, phone2, br2, yr2, cg2)
            done(ok, msg)
        st.divider()
        st.caption("Deleting cannot be undone.")
        sure = st.checkbox(f"Yes, delete {cur['name']}", key=f"sure_{sid}")
        if st.button("Delete student", disabled=not sure, key=f"del_{sid}"):
            if db.delete(sid):
                done(True, f"Deleted {cur['name']}.")
            else:
                done(False, "That student was already deleted.")
