
#!/usr/bin/env python3
# app_mrd_calculator.py

from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta

import streamlit as st

APP_TITLE = "🎖️ Military MRD Calculator (Configurable)"

st.set_page_config(page_title="MRD Calculator", page_icon="🎖️", layout="centered")
st.title(APP_TITLE)
st.caption(
    "This tool estimates an MRD by comparing an age cap, years-of-service cap, and AFS cap. "
    "All caps are configurable. For official determinations, consult your personnel/human resources office."
)

# --------------------------
# Utilities
# --------------------------
def ymd_to_days(y:int, m:int, d:int) -> int:
    # Convert Y/M/D duration to an approximate day count (uses 30-day months, 365-day years)
    return y*365 + m*30 + d

def add_years(d: date, years: int) -> date:
    return (datetime.combine(d, datetime.min.time()) + relativedelta(years=years)).date()

def add_ymd(d: date, y:int, m:int, dd:int) -> date:
    return (datetime.combine(d, datetime.min.time()) + relativedelta(years=y, months=m, days=dd)).date()

def clamp_none(dt):
    return dt if isinstance(dt, date) else None

def earliest(*dates):
    vals = [d for d in dates if isinstance(d, date)]
    return min(vals) if vals else None

# --------------------------
# Preset examples (EDIT THESE to your org/policy)
# --------------------------
EXAMPLE_PRESETS = {
    # These are EXAMPLES. Replace with values validated by your policy office.
    # Keys are purely labels for the dropdown; they just pre-fill the fields below.
    "Reserve Officer (example)": dict(age_cap_years=60, ycs_cap_years=28, afs_cap_years=20),
    "Reserve Enlisted (example)": dict(age_cap_years=60, ycs_cap_years=30, afs_cap_years=20),
    "Active Officer (example)": dict(age_cap_years=62, ycs_cap_years=30, afs_cap_years=30),
    "Active Enlisted (example)": dict(age_cap_years=62, ycs_cap_years=30, afs_cap_years=30),
}

# --------------------------
# Inputs
# --------------------------
with st.form("mrd_inputs"):
    st.subheader("Member Info")

    c_top1, c_top2 = st.columns(2)
    with c_top1:
        component = st.selectbox("Component", ["Reserve/Guard", "Active Duty"], index=0)
        grade = st.selectbox("Grade", ["O-1","O-2","O-3","O-4","O-5","O-6","O-7","O-8","O-9","O-10",
                                       "W-1","W-2","W-3","W-4","W-5",
                                       "E-1","E-2","E-3","E-4","E-5","E-6","E-7","E-8","E-9"], index=10)
    with c_top2:
        dob = st.date_input("Date of Birth", value=date(1985,1,1))
        initial_appt = st.date_input("Initial appointment/enlist date", value=date(2008,6,1))

    st.divider()

    st.subheader("Current Active Federal Service (AFS)")
    c_afs1, c_afs2, c_afs3 = st.columns(3)
    with c_afs1:
        afs_y = st.number_input("AFS years", min_value=0, max_value=60, value=10, step=1)
    with c_afs2:
        afs_m = st.number_input("AFS months", min_value=0, max_value=11, value=0, step=1)
    with c_afs3:
        afs_d = st.number_input("AFS days", min_value=0, max_value=30, value=0, step=1)

    st.caption("If you track exact AFS by orders, enter your current total here. The tool can optionally "
               "assume continuous AFS from today to project an AFS-cap date.")

    st.divider()

    st.subheader("Rule Caps (configure)")
    preset = st.selectbox("Preset (optional; examples only)", list(EXAMPLE_PRESETS.keys()), index=0)
    preset_vals = EXAMPLE_PRESETS[preset]

    c_rules1, c_rules2, c_rules3 = st.columns(3)
    with c_rules1:
        age_cap_years = st.number_input("Age cap (years)", 30, 70,
                                        value=preset_vals["age_cap_years"], step=1,
                                        help="E.g., 60 for RC; 62 for Active in some cases.")
    with c_rules2:
        ycs_cap_years = st.number_input("Max years of service (cap)", 10, 40,
                                        value=preset_vals["ycs_cap_years"], step=1,
                                        help="EX: max commissioned service or HYT-like cap used by your org.")
    with c_rules3:
        afs_cap_years = st.number_input("AFS cap (years)", 10, 40,
                                        value=preset_vals["afs_cap_years"], step=1,
                                        help="If your org has an AFS-based mandatory retirement trigger.")

    assume_continuous_afs = st.checkbox("Assume continuous AFS from today to compute AFS-cap date", value=True)

    submitted = st.form_submit_button("Compute MRD", type="primary")

# --------------------------
# Compute
# --------------------------
if submitted:
    today = date.today()

    # Age MRD
    age_mrd = add_years(dob, age_cap_years)

    # YCS MRD (from initial appointment/enlist date)
    ycs_mrd = add_years(initial_appt, ycs_cap_years)

    # AFS MRD (if using a cap)
    afs_current_days = ymd_to_days(int(afs_y), int(afs_m), int(afs_d))
    afs_cap_days = ymd_to_days(int(afs_cap_years), 0, 0)

    if afs_cap_days <= 0:
        afs_mrd = None
        afs_note = "No AFS cap configured."
    else:
        if afs_current_days >= afs_cap_days:
            afs_mrd = today  # already at/over cap
            afs_note = "Current AFS already meets/exceeds cap."
        else:
            remaining_days = afs_cap_days - afs_current_days
            if assume_continuous_afs:
                afs_mrd = today + timedelta(days=remaining_days)
                afs_note = f"AFS MRD assumes continuous AFS from today for ~{remaining_days} days."
            else:
                afs_mrd = None
                afs_note = f"~{remaining_days} days AFS remaining to reach cap (no date projected)."

    final_mrd = earliest(age_mrd, ycs_mrd, afs_mrd)

    # --------------------------
    # Output
    # --------------------------
    st.subheader("Results")
    colA, colB = st.columns(2)
    with colA:
        st.markdown(f"**Age MRD:**  {age_mrd.isoformat() if age_mrd else '—'}  \n"
                    f"**YCS MRD:**  {ycs_mrd.isoformat() if ycs_mrd else '—'}  \n"
                    f"**AFS MRD:**  {afs_mrd.isoformat() if afs_mrd else '—'}  \n"
                    f"<span style='color:#6b7280'>({afs_note})</span>", unsafe_allow_html=True)
    with colB:
        st.success(f"**Estimated MRD (earliest of above):**  {final_mrd.isoformat() if final_mrd else '—'}")

    st.divider()
    with st.expander("Disclaimers & how to customize"):
        st.markdown(
            "- **This is a planning aid only.** MRD is governed by statute and service policy (e.g., Title 10 sections "
            "on removal/retirement, service instructions, and personnel directives). Rules vary by **component, rank, warfare specialty, "
            "and special categories** and do change.\n"
            "- Ask your S1/MPF/HRO/JAG for authoritative guidance for your case.\n"
            "- Use the **preset** dropdown only as a starter. Update caps above to match your **current** policy.\n"
            "- If AFS is intermittent (orders), leave “assume continuous AFS” off—the tool will show remaining days rather than a date."
        )
