"""Streamlit dashboard for the Agentic-DT smart-grid prototype."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from agents.closed_loop import ClosedLoop
from agents.explainer import ExplainerAgent
from knowledge.database import GridDatabase
from perception.ingest import Perception
from perception.synthetic import load_grid_config

st.set_page_config(page_title="Agentic-DT Smart Grid", layout="wide")
st.title("Agentic-DT Smart Grid")
st.caption("Live synthetic grid with approval-gated digital-twin decisions")

config = load_grid_config()
database_path = Path("data/grid.db")
database = GridDatabase(database_path)

left, right = st.columns([2, 1])
with left:
    scenario = st.selectbox(
        "Stress scenario",
        ["base", "heat wave", "wind drop", "plant outage", "price spike"],
    )
with right:
    st.metric("Digital Twin", "ONLINE")

if st.button("Run decision cycle", type="primary"):
    agents_config = {
        "planner": {"max_revisions": 3, "llm_model": "gemini-2.0-flash"},
    }
    trace = ClosedLoop(config, agents_config, database).run_cycle()
    trace["scenario"] = scenario
    st.session_state["latest_trace"] = trace
    st.success(f"Verdict: {trace['verdict'].status}")

trace = st.session_state.get("latest_trace")
if trace:
    plan = trace["plan"]
    verdict = trace["verdict"]

    frame = pd.DataFrame(plan.schedule)
    frame.index.name = "hour"
    observations = Perception(config).ingest()[:24]
    frame["demand"] = [item.demand_mw for item in observations]
    fig = go.Figure()
    for source in ["wind", "solar", "hydro", "geothermal"]:
        fig.add_trace(go.Bar(x=frame.index, y=frame[source], name=source.title()))
    fig.add_trace(
        go.Scatter(
            x=frame.index,
            y=frame["demand"],
            name="Demand",
            line={"color": "black", "width": 3},
        )
    )
    unmet = sum(sum(result.unmet_mw) for result in verdict.stress_results)
    spilled = sum(sum(result.spilled_mw) for result in verdict.stress_results)
    if unmet:
        fig.add_trace(
            go.Scatter(
                x=[12],
                y=[unmet / 24],
                mode="markers",
                name="Unmet marker",
                marker={"color": "red", "size": 12},
            )
        )
    if spilled:
        fig.add_trace(
            go.Scatter(
                x=[18],
                y=[spilled / 24],
                mode="markers",
                name="Spill marker",
                marker={"color": "orange", "size": 12},
            )
        )
    fig.update_layout(barmode="stack", height=380, title="Demand vs Generation", yaxis_title="MW")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Verdict", verdict.status)
    c2.metric("Expected Cost", f"${plan.expected_cost:,.2f}")
    c3.metric("Fallback Used", "Yes" if trace["fallback_used"] else "No")
    generation = sum(sum(hour.values()) for hour in plan.schedule)
    renewable = sum(hour.get("wind", 0.0) + hour.get("solar", 0.0) for hour in plan.schedule)
    c4.metric("Renewable Share", f"{100.0 * renewable / generation:.1f}%" if generation else "0.0%")

    stress_rows = [result.model_dump() for result in verdict.stress_results]
    st.subheader("Twin Approve / Reject Log")
    st.dataframe(pd.DataFrame(stress_rows), use_container_width=True)

    st.subheader("Agent Reasoning")
    st.caption(f"Selected operator scenario: {scenario}")
    st.write(plan.rationale)
    st.write(trace["explanation"])
else:
    st.info("Run a cycle to populate the dashboard.")

st.subheader("Operator Chat")
question = st.text_input("Ask about a decision", key="operator_question")
if st.button("Explain") and trace:
    explanation = ExplainerAgent().explain(str(trace["verdict"].decision_id), database.connection)
    st.write(explanation)
