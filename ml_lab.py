"""Module 2 on its own, in Streamlit:  streamlit run ml_lab.py"""
import altair as alt
import pandas as pd
import streamlit as st

from tacet.risk import LABELS, bundle, risk
from tacet.risk_data import FEATURES, load

st.set_page_config(page_title="TACET ML lab", layout="wide")
data = st.cache_data(load)()
INK, ORANGE = "#6a2c91", "#e0702e"

st.title("Who should get a kidney test first?")
st.caption("24,616 adults from the US NHANES survey, 2013 to 2023. Educational prototype, not a medical device.")
explore, predict, batch = st.tabs(["Explore the data", "Estimate one person", "Score a file"])

with explore:
    left, right = st.columns([1, 3])
    cycles = left.multiselect("Survey years", sorted(data.cycle.unique()), default=sorted(data.cycle.unique()))
    ages = left.slider("Age", 18, 80, (18, 80))
    view = data[data.cycle.isin(cycles) & data.age.between(*ages)]
    left.metric("People", f"{len(view):,}")
    if view.empty:
        right.info("No one matches these filters.")
    else:
        left.metric("eGFR below 60", f"{view.low_egfr.mean():.1%}")
        points = view.sample(min(3000, len(view)), random_state=0)
        right.altair_chart(alt.Chart(points).mark_circle(size=22, opacity=.45).encode(
            x=alt.X("age", title="Age (80 means 80 or older)", scale=alt.Scale(domain=ages)), y=alt.Y("egfr", title="eGFR"),
            color=alt.Color("low_egfr:N", title="eGFR below 60", scale=alt.Scale(domain=[0, 1], range=[INK, ORANGE]), legend=alt.Legend(labelExpr="datum.value == 1 ? 'Yes' : 'No'")),
            tooltip=["age", "egfr", "creatinine"]).properties(height=380), width="stretch")
        factor = st.selectbox("Compare the share of low eGFR by", ["hypertension", "diabetes", "heart_failure", "stroke", "smoker", "female", "ethnicity"], format_func=lambda f: LABELS.get(f, f.title()))
        names = {1.0: "Female" if factor == "female" else "Yes", 0.0: "Male" if factor == "female" else "No"}
        group = view.assign(group=view[factor].replace(names) if factor == "ethnicity" else view[factor].map(names), band=pd.cut(view.age, [17, 49, 64, 80], labels=["18-49", "50-64", "65+"]))
        rate = group.dropna(subset=["group"]).groupby(["band", "group"], observed=True).low_egfr.agg(share="mean", people="size").reset_index()
        st.altair_chart(alt.Chart(rate).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("band:N", title="Age band"), xOffset="group:N", y=alt.Y("share", title="Share with eGFR below 60", axis=alt.Axis(format="%")),
            color=alt.Color("group:N", title=None, scale=alt.Scale(range=["#3d7cc9", ORANGE, INK, "#1a8f7a", "#7b6d83", "#c9a227"])),
            tooltip=["band", "group", alt.Tooltip("share", format=".1%"), "people"]).properties(height=300), width="stretch")
        st.caption("Split by age on purpose: age is linked to almost everything here and would otherwise mislead.")

with predict:
    a, b, c = st.columns(3)
    values = {"age": a.slider("Age ", 18, 80, 71), "female": float(a.radio("Sex", ["Female", "Male"], horizontal=True) == "Female")}
    for col, f, lo, hi, default in [(a, "bmi", 15., 60., 27.), (b, "waist", 55., 180., 98.), (b, "sbp", 80., 230., 140.), (b, "dbp", 40., 130., 76.)]:
        values[f] = col.number_input(LABELS[f], lo, hi, default)
    for f in ["hypertension", "diabetes", "cholesterol", "heart_failure", "heart_disease", "stroke", "smoker"]:
        values[f] = float(c.checkbox(LABELS[f], value=f == "hypertension"))
    r = risk(values)
    st.metric("Estimated chance that eGFR is below 60", f"{r['probability']:.0%}", help=f"Model: {r['model']}")
    st.altair_chart(alt.Chart(pd.DataFrame(r["contributions"])).mark_bar(cornerRadius=3).encode(
        x=alt.X("log_odds", title="Effect on the estimate, in log-odds, compared with a typical adult"), y=alt.Y("label", sort="-x", title=None),
        color=alt.condition("datum.log_odds > 0", alt.value(ORANGE), alt.value("#3d7cc9")), tooltip=["label", "value", "log_odds"]), width="stretch")

with batch:
    st.write("Upload a CSV with these columns. Missing cells are allowed, except age. Yes/no columns use 1 and 0.")
    st.code(", ".join(FEATURES))
    file = st.file_uploader("CSV file", type="csv")
    if file:
        try:
            table = pd.read_csv(file)
            missing = [f for f in FEATURES if f not in table]
            if missing or table.age.isna().any():
                st.error(f"Missing columns: {', '.join(missing)}" if missing else "Some rows have no age.")
            else:
                table["risk"] = bundle()["model"].predict_proba(table[FEATURES].astype(float))[:, 1].round(4)
                st.dataframe(table.sort_values("risk", ascending=False), width="stretch")
                st.download_button("Download", table.to_csv(index=False), "scored.csv")
        except (ValueError, pd.errors.ParserError) as e:
            st.error(f"This file could not be read: {e}")
