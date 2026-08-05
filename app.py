import streamlit as st
from db import init_db, add_student, get_all_students, get_student, delete_student, student_count, FACTORS
from matching import find_matches, FACTOR_LABELS

st.set_page_config(page_title="Hostel-mate Matcher", page_icon="🏠", layout="wide")
init_db()

# Auto-seed demo data on first run (fresh deploy = empty DB, since the .db file
# is gitignored). This keeps the live app usable immediately without manual setup.
if student_count() == 0:
    from generate_data import main as seed_demo_data
    seed_demo_data()

st.title("🏠 Hostel-mate Compatibility Matcher")
st.caption(
    "Random hostel allotment causes avoidable roommate conflicts. This tool matches "
    "students on lifestyle compatibility using weighted similarity — not luck."
)

tab_match, tab_add, tab_directory = st.tabs(["🔍 Find My Matches", "➕ Add My Profile", "📋 All Students"])

# ---------------------------------------------------------------- ADD PROFILE
with tab_add:
    st.subheader("Fill your preferences")
    st.write(
        "For each preference, also rate **how much it matters to you** (1 = don't care, "
        "5 = dealbreaker). This is what makes the matching explainable instead of a black box."
    )

    with st.form("add_profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Your name")
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            hostel_block = st.selectbox("Hostel block", ["Block A", "Block B", "Block C"])
            budget_range = st.selectbox(
                "Budget range", ["Low (< ₹5k/mo)", "Medium (₹5k-9k/mo)", "High (> ₹9k/mo)"]
            )
            home_state = st.text_input("Home state (optional)")

        with col2:
            sleep_schedule = st.selectbox("Sleep schedule", ["Early Riser", "Night Owl"])
            food_habit = st.selectbox("Food habit", ["Vegetarian", "Non-Vegetarian"])
            cooks_at_home = st.selectbox("Cook at home?", ["Yes", "No"])
            study_style = st.selectbox("Preferred study style", ["Silent", "Background Noise/Music"])
            study_time = st.selectbox("When do you usually study?", ["Early Studier", "Night Studier"])
            smoking = st.selectbox("Smoking", ["No", "Yes"])

        st.markdown("---")
        c1, c2, c3 = st.columns(3)
        with c1:
            cleanliness = st.slider("Cleanliness (1=messy, 5=very tidy)", 1, 5, 3)
        with c2:
            noise_tolerance = st.slider("Noise tolerance (1=low, 5=high)", 1, 5, 3)
        with c3:
            guest_frequency = st.slider("How often you have guests over (1=rare, 5=often)", 1, 5, 3)

        st.markdown("#### How much does each factor matter to you? (1 = don't care, 5 = dealbreaker)")
        weights = {}
        wcols = st.columns(3)
        for i, f in enumerate(FACTORS):
            with wcols[i % 3]:
                weights[f] = st.slider(FACTOR_LABELS[f], 1, 5, 3, key=f"w_{f}")

        submitted = st.form_submit_button("Save my profile", type="primary")

        if submitted:
            if not name.strip():
                st.error("Please enter your name.")
            else:
                profile = {
                    "name": name.strip(), "gender": gender, "hostel_block": hostel_block,
                    "budget_range": budget_range, "sleep_schedule": sleep_schedule,
                    "cleanliness": cleanliness, "food_habit": food_habit,
                    "cooks_at_home": cooks_at_home, "study_style": study_style,
                    "study_time": study_time, "noise_tolerance": noise_tolerance,
                    "guest_frequency": guest_frequency, "smoking": smoking,
                    "home_state": home_state.strip(), "weights": weights,
                }
                new_id = add_student(profile)
                st.success(f"Profile saved! Your student ID is **{new_id}**. "
                           f"Go to 'Find My Matches' and enter this ID to see your matches.")

# ---------------------------------------------------------------- FIND MATCHES
with tab_match:
    st.subheader("Find compatible roommates")
    all_students = get_all_students()
    if not all_students:
        st.info("No profiles yet. Add one in the 'Add My Profile' tab first.")
    else:
        id_options = {f"{s['id']} — {s['name']}": s["id"] for s in all_students}
        chosen_label = st.selectbox("Select your profile", list(id_options.keys()))
        target_id = id_options[chosen_label]

        colf1, colf2, colf3 = st.columns(3)
        with colf1:
            require_block = st.checkbox("Must be same hostel block", value=True)
        with colf2:
            require_budget = st.checkbox("Must be same budget range", value=True)
        with colf3:
            top_n = st.number_input("Number of matches to show", 1, 10, 5)

        if st.button("Find my top matches", type="primary"):
            target = get_student(target_id)
            candidates = get_all_students()
            matches = find_matches(
                target, candidates, top_n=top_n,
                require_same_block=require_block, require_same_budget=require_budget
            )
            if not matches:
                st.warning(
                    "No candidates passed the hard constraints (gender/block/budget). "
                    "Try unchecking the block or budget filters."
                )
            else:
                st.success(f"Found {len(matches)} compatible match(es) for **{target['name']}**")
                for rank, m in enumerate(matches, start=1):
                    s = m["student"]
                    with st.expander(f"#{rank} — {s['name']} · {m['score']}% compatible", expanded=(rank == 1)):
                        cA, cB = st.columns([1, 2])
                        with cA:
                            st.metric("Compatibility score", f"{m['score']}%")
                            st.write(f"**Block:** {s['hostel_block']}")
                            st.write(f"**Budget:** {s['budget_range']}")
                            st.write(f"**Home state:** {s['home_state'] or '—'}")
                        with cB:
                            st.write("**Why you matched:**")
                            for row in m["breakdown"]:
                                icon = "✅" if row["agree"] else "⚠️"
                                st.write(
                                    f"{icon} **{row['factor']}** — you: *{row['a_value']}*, "
                                    f"them: *{row['b_value']}* (importance: {row['importance']}/5)"
                                )
                            if m["friction_points"]:
                                st.write("**Potential friction points:**")
                                for fp in m["friction_points"]:
                                    st.warning(fp)
                            else:
                                st.write("No significant friction points detected. 🎉")

# ---------------------------------------------------------------- DIRECTORY
with tab_directory:
    st.subheader("All registered students")
    all_students = get_all_students()
    st.write(f"**{len(all_students)}** students registered.")
    if all_students:
        import pandas as pd
        df = pd.DataFrame(all_students)
        display_cols = ["id", "name", "gender", "hostel_block", "budget_range",
                         "sleep_schedule", "food_habit", "cleanliness", "home_state"]
        st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

        with st.expander("Remove a profile"):
            del_id = st.number_input("Student ID to delete", min_value=1, step=1)
            if st.button("Delete profile"):
                delete_student(int(del_id))
                st.success(f"Deleted student {del_id}. Refresh to see the updated list.")
                st.rerun()

st.markdown("---")
st.caption(
    "Built with Python, Streamlit, SQLite & Scikit-learn-style weighted cosine similarity. "
    "Matching = hard constraints (gender/block/budget) filter candidates, then a mutual-weighted "
    "similarity score ranks them, with an explainable per-factor breakdown."
)
