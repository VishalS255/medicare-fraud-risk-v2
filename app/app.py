import joblib
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Medicare Fraud Risk Calculator", layout="wide")


# ---------- Load the model and the helper files (only once) ----------
@st.cache_resource
def load_files():
    model = joblib.load("model/fraud_pipeline.joblib")
    typical = pd.read_csv("model/typical_values.csv", index_col="prscrbr_type")
    limits = pd.read_csv("model/score_limits.csv")
    return model, typical, limits


model, typical, limits = load_files()

# The model already knows all the state codes
states = list(model.named_steps["prep"].named_transformers_["cat"].categories_[1])


# ---------- Calculate the 26 features, same as in the notebook ----------
def hide_small(patients):
    # Medicare hides counts from 1 to 10. In the notebook we filled them with 5
    return 5 if patients <= 10 else patients


def make_features(doctor_type, state, claims, patients, cost,
                  old_claims, old_patients, old_cost, has_old_data):
    t = typical.loc[doctor_type]          # typical doctor of this type
    benes = hide_small(patients)
    days = claims * t["days_per_claim"]   # the user does not enter the days

    # No old data = no change
    if has_old_data:
        old_benes = hide_small(old_patients)
    else:
        old_claims, old_benes, old_cost = claims, benes, cost

    row = {
        # Doctor
        "prscrbr_type": doctor_type,
        "state": state,
        "tot_clms": claims,
        "tot_benes_hidden": int(patients <= 10),
        # Ratios
        "cost_per_patient": cost / benes,
        "days_per_patient": days / benes,
        "claims_per_patient": claims / benes,
        "cost_per_claim": cost / claims,
        "days_per_claim": t["days_per_claim"],
        # Compared with the same doctor type
        "cost_per_patient_vs_peers": (cost / benes) / t["cost_per_patient"],
        "days_per_patient_vs_peers": (days / benes) / t["days_per_patient"],
        "claims_per_patient_vs_peers": (claims / benes) / t["claims_per_patient"],
        # Compared with two years before
        "claims_change": (claims + 1) / (old_claims + 1),
        "cost_change": (cost + 1) / (old_cost + 1),
        "patients_change": (benes + 1) / (old_benes + 1),
        "no_old_data": int(not has_old_data),
        # Not entered by the user, so we use the typical value
        "opioid_hidden": 0,
    }
    for col in ["brand_share", "lis_share", "ge65_share", "ruca",
                "bene_avg_age", "bene_avg_risk_scre", "opioid_prscrbr_rate",
                "antbtc_tot_clms", "antpsyct_ge65_tot_clms"]:
        row[col] = t[col]

    return pd.DataFrame([row])[list(model.feature_names_in_)]


# ---------- Page ----------
st.title("Medicare Fraud Risk Calculator")
st.write("Enter a doctor's yearly numbers. The model says who investigators should check first.")

left, right = st.columns([3, 2], gap="large")

with left:
    c1, c2 = st.columns(2)
    types = list(typical.index)
    doctor_type = c1.selectbox("Doctor type", types, index=types.index("General Practice"))
    state = c2.selectbox("US state", states, index=states.index("FL"))

    # Start with a typical doctor of this type
    t = typical.loc[doctor_type]
    start_claims = max(11, int(t["tot_clms"]))
    start_patients = max(1, int(t["tot_benes"]))
    start_cost = max(1, int(t["tot_drug_cst"]))

    now, before = st.columns(2)
    with now:
        st.subheader("Now")
        claims = st.number_input("Prescriptions in one year", 11, 1_000_000, start_claims, key=f"claims {doctor_type}")
        patients = st.number_input("Patients", 1, 100_000, start_patients, key=f"patients {doctor_type}")
        cost = st.number_input("Drug cost ($)", 1, 100_000_000, start_cost, key=f"cost {doctor_type}")
    with before:
        st.subheader("Two years before")
        has_old_data = st.checkbox("The doctor has data from two years before", value=True)
        off = not has_old_data
        old_claims = st.number_input("Prescriptions in one year", 11, 1_000_000, start_claims, key=f"old claims {doctor_type}", disabled=off)
        old_patients = st.number_input("Patients", 1, 100_000, start_patients, key=f"old patients {doctor_type}", disabled=off)
        old_cost = st.number_input("Drug cost ($)", 1, 100_000_000, start_cost, key=f"old cost {doctor_type}", disabled=off)

X = make_features(doctor_type, state, claims, patients, cost,
                  old_claims, old_patients, old_cost, has_old_data)
score = float(model.predict_proba(X)[0, 1])
position = float(np.interp(score, limits["score"], limits["percentile"]))

with right:
    st.subheader("Result")
    m1, m2 = st.columns(2)
    m1.metric("Risk score (0 to 1)", f"{score:.2f}")
    m2.metric("Higher than (% of doctors)", f"{min(position, 99.9):.1f}%")

    if position >= 99:
        st.error("Top 1%: check this doctor first")
    elif position >= 90:
        st.warning("Top 10%: check if there is time")
    else:
        st.success("Not in the top 10%: low priority")

    f = X.iloc[0]
    table = pd.DataFrame({
        "This doctor": [f"{f['claims_per_patient']:.1f}", f"${f['cost_per_patient']:,.0f}",
                        f"{f['claims_change']:.2f}x" if has_old_data else "no old data"],
        "Typical": [f"{t['claims_per_patient']:.1f}", f"${t['cost_per_patient']:,.0f}", "1.00x"],
    }, index=["Prescriptions per patient", "Drug cost per patient", "Prescriptions vs two years before"])
    st.table(table)

st.divider()
st.caption(
    "This is a study project. The score is not a probability and not proof of fraud. A person must make the final decision. "
    "Typical values for the same doctor type (2023) are used for everything you do not enter. "
    "The app contains no data about any single doctor. "
    "Test ROC-AUC: 0.840. Code: github.com/VishalS255/medicare-fraud-risk-v2"
)
