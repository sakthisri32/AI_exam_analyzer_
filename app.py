"""
app.py
------
ExamGap AI – Streamlit Frontend
Full student-facing UI with upload, analysis, heatmap, study plan, and progress tracking.

Run: streamlit run app.py
(Ensure FastAPI backend is running on port 8000 first)
"""

import io
import json
import os
import time

import httpx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config.settings import BACKEND_BASE_URL

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="ExamGap AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

API = f"{BACKEND_BASE_URL}/api/v1"

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
    }

    .main-header {
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #4338ca 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
    }

    .main-header h1 { font-size: 2.4rem; font-weight: 700; margin: 0; }
    .main-header p  { font-size: 1.05rem; opacity: 0.85; margin: 0.4rem 0 0; }

    .metric-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    .metric-card .label { font-size: 0.8rem; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; }
    .metric-card .value { font-size: 2rem; font-weight: 700; color: #1e1b4b; }

    .concept-card {
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
        border-left: 5px solid;
    }
    .concept-weak     { background: #fef2f2; border-color: #ef4444; }
    .concept-moderate { background: #fefce8; border-color: #eab308; }
    .concept-strong   { background: #f0fdf4; border-color: #22c55e; }

    .concept-card h4  { margin: 0 0 0.3rem; font-size: 1rem; font-weight: 600; }
    .concept-card p   { margin: 0; font-size: 0.88rem; color: #374151; }

    .recovery-badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-green { background: #dcfce7; color: #166534; }
    .badge-red   { background: #fee2e2; color: #991b1b; }

    .day-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.6rem;
    }
    .day-card h5 { margin: 0 0 0.4rem; font-weight: 600; color: #1e1b4b; }
    .day-card ul { margin: 0; padding-left: 1.2rem; }
    .day-card li { font-size: 0.88rem; color: #374151; }

    .resource-item {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 0.6rem 0.9rem;
        margin-bottom: 0.4rem;
        font-size: 0.88rem;
    }

    .sidebar-nav .stRadio > label { font-weight: 600; }

    .stButton > button {
        background: linear-gradient(135deg, #4338ca, #6366f1);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
    }
    .stButton > button:hover { opacity: 0.9; }

    .section-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #1e1b4b;
        border-bottom: 2px solid #e5e7eb;
        padding-bottom: 0.5rem;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
  <h1>🎯 ExamGap AI</h1>
  <p>AI-Powered Exam Performance Analyzer & Concept Gap Finder</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar navigation ────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📌 Navigation")
    page = st.radio(
        "Go to",
        ["🔍 Analyze Exam", "📊 Progress Dashboard", "🗂️ History"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown("**Backend status**")
    try:
        r = httpx.get(f"{API}/health", timeout=3)
        if r.status_code == 200:
            st.success("✅ Backend connected")
        else:
            st.error("⚠️ Backend error")
    except Exception:
        st.error("❌ Backend offline\nStart with:\n`uvicorn main:app --reload`")
    st.markdown("---")
    st.caption("ExamGap AI v1.0 | Hackathon Edition")


# ═══════════════════════════════════════════════════════════════
# PAGE 1 – ANALYZE EXAM
# ═══════════════════════════════════════════════════════════════

if page == "🔍 Analyze Exam":

    st.markdown('<div class="section-title">Step 1 — Student Details</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        student_name = st.text_input("Student Name *", placeholder="e.g. Arjun Sharma")
        subject = st.text_input("Subject *", placeholder="e.g. Mathematics")
    with col2:
        exam_name = st.text_input("Exam / Test Name *", placeholder="e.g. Unit Test 2")
        learning_goal = st.text_input("Learning Goal", placeholder="e.g. Score above 80% in finals")

    plan_days = st.select_slider("Revision Plan Duration", options=[3, 7, 14, 21], value=7)

    st.markdown("---")
    st.markdown('<div class="section-title">Step 2 — Upload Files</div>', unsafe_allow_html=True)

    col_csv, col_sheet = st.columns(2)
    with col_csv:
        st.markdown("**📄 Exam Result CSV**")
        st.caption("Columns: topic, marks, max_marks")
        csv_file = st.file_uploader("Upload CSV", type=["csv"], key="csv_upload")
        if csv_file:
            st.success(f"✅ {csv_file.name} ready")
            # Quick preview
            try:
                preview_df = pd.read_csv(io.BytesIO(csv_file.read()))
                csv_file.seek(0)
                st.dataframe(preview_df.head(5), use_container_width=True)
            except Exception:
                pass

    with col_sheet:
        st.markdown("**🖼️ Answer Sheet (Image / PDF)**")
        st.caption("JPG, PNG, PDF supported. OCR will extract text.")
        answer_file = st.file_uploader("Upload Answer Sheet", type=["jpg", "jpeg", "png", "pdf", "bmp"], key="answer_upload")
        if answer_file:
            st.success(f"✅ {answer_file.name} ready")
            if answer_file.type and answer_file.type.startswith("image"):
                st.image(answer_file, caption="Uploaded image", use_column_width=True)

    st.markdown("---")

    # Demo mode note
    if not csv_file and not answer_file:
        st.info("💡 **Demo tip:** Upload the sample CSV from `data/sample_exam.csv` to try the app instantly!")

    analyze_btn = st.button("🚀 Analyze & Generate Plan", use_container_width=True)

    if analyze_btn:
        if not student_name.strip():
            st.error("Please enter a student name.")
            st.stop()
        if not subject.strip():
            st.error("Please enter a subject.")
            st.stop()
        if not exam_name.strip():
            st.error("Please enter an exam name.")
            st.stop()

        with st.spinner("🤖 AI is analyzing your exam... this may take 15-30 seconds"):
            try:
                files = {}
                data = {
                    "student_name": student_name,
                    "subject": subject,
                    "exam_name": exam_name,
                    "learning_goal": learning_goal,
                    "plan_days": str(plan_days),
                }

                if csv_file:
                    csv_file.seek(0)
                    files["csv_file"] = (csv_file.name, csv_file.read(), "text/csv")
                if answer_file:
                    answer_file.seek(0)
                    files["answer_file"] = (answer_file.name, answer_file.read(), answer_file.type or "application/octet-stream")

                resp = httpx.post(
                    f"{API}/analyze",
                    data=data,
                    files=files if files else None,
                    timeout=120,
                )
                resp.raise_for_status()
                result = resp.json()
                st.session_state["last_result"] = result
                st.session_state["last_student"] = student_name

            except httpx.ConnectError:
                st.error("❌ Cannot connect to backend. Start it with: `uvicorn main:app --reload`")
                st.stop()
            except httpx.HTTPStatusError as e:
                st.error(f"API Error {e.response.status_code}: {e.response.text}")
                st.stop()
            except Exception as e:
                st.error(f"Unexpected error: {e}")
                st.stop()

        st.success("✅ Analysis complete!")

    # ── Display results ───────────────────────────────────────
    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        st.markdown("---")

        # ── Overview metrics ──
        st.markdown('<div class="section-title">📈 Overview</div>', unsafe_allow_html=True)
        concepts = result.get("concepts", [])
        weak_ct = sum(1 for c in concepts if c.get("mastery_level") == "weak")
        mod_ct  = sum(1 for c in concepts if c.get("mastery_level") == "moderate")
        str_ct  = sum(1 for c in concepts if c.get("mastery_level") == "strong")
        score_pct = result.get("overall_score_percent", 0)

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Overall Score", f"{score_pct:.1f}%")
        m2.metric("Total Topics", len(concepts))
        m3.metric("🔴 Weak", weak_ct)
        m4.metric("🟡 Moderate", mod_ct)
        m5.metric("🟢 Strong", str_ct)

        if result.get("summary"):
            st.info(f"**AI Summary:** {result['summary']}")

        # ── Heatmap ──────────────────────────────────────────
        st.markdown("---")
        st.markdown('<div class="section-title">🌡️ Exam Readiness Heatmap</div>', unsafe_allow_html=True)
        heatmap = result.get("heatmap", [])

        if heatmap:
            heatmap_df = pd.DataFrame(heatmap)
            fig_heatmap = go.Figure(go.Bar(
                x=heatmap_df["concept"],
                y=heatmap_df["score_pct"],
                marker_color=heatmap_df["color"],
                text=[f"{p:.1f}%" for p in heatmap_df["score_pct"]],
                textposition="outside",
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Score: %{y:.1f}%<br>"
                    "<extra></extra>"
                ),
            ))
            fig_heatmap.update_layout(
                yaxis=dict(title="Score %", range=[0, 110]),
                xaxis=dict(title=""),
                height=350,
                plot_bgcolor="white",
                paper_bgcolor="white",
                margin=dict(t=20, b=40),
                showlegend=False,
            )
            fig_heatmap.add_hline(y=70, line_dash="dash", line_color="#22c55e", annotation_text="Strong threshold (70%)")
            fig_heatmap.add_hline(y=40, line_dash="dash", line_color="#eab308", annotation_text="Moderate threshold (40%)")
            st.plotly_chart(fig_heatmap, use_container_width=True)

        # ── Recovery predictor ────────────────────────────────
        st.markdown('<div class="section-title">🔮 Smart Recovery Predictor</div>', unsafe_allow_html=True)
        recovery = result.get("recovery_priority", [])
        if recovery:
            rec_df = pd.DataFrame(recovery)
            col_r1, col_r2 = st.columns([2, 3])
            with col_r1:
                st.markdown("**Priority order to study:**")
                for item in recovery:
                    badge_cls = "badge-green" if item.get("is_recoverable") else "badge-red"
                    badge_txt = "✅ Recoverable" if item.get("is_recoverable") else "⚠️ High Risk"
                    st.markdown(f"""
                    <div class="concept-card concept-{'weak' if item['mastery_level']=='weak' else 'moderate'}">
                        <h4>#{item['priority']} {item['concept']}
                        <span class="recovery-badge {badge_cls}">{badge_txt}</span></h4>
                        <p><b>Score:</b> {item['score_pct']:.1f}% &nbsp;|&nbsp;
                           <b>Effort:</b> {item.get('effort','—')}</p>
                        <p>{item.get('recovery_reason', '')}</p>
                    </div>
                    """, unsafe_allow_html=True)
            with col_r2:
                if len(rec_df) > 0:
                    colors = ["#22c55e" if r else "#ef4444" for r in rec_df["is_recoverable"]]
                    fig_rec = go.Figure(go.Bar(
                        x=rec_df["score_pct"],
                        y=rec_df["concept"],
                        orientation="h",
                        marker_color=colors,
                        text=[f"{p:.0f}%" for p in rec_df["score_pct"]],
                        textposition="outside",
                    ))
                    fig_rec.update_layout(
                        height=max(250, len(rec_df) * 50),
                        xaxis=dict(title="Score %", range=[0, 115]),
                        yaxis=dict(autorange="reversed"),
                        plot_bgcolor="white",
                        paper_bgcolor="white",
                        margin=dict(t=10, b=30),
                        showlegend=False,
                    )
                    st.plotly_chart(fig_rec, use_container_width=True)

        # ── Concept cards ─────────────────────────────────────
        st.markdown("---")
        st.markdown('<div class="section-title">📋 Concept-Level Analysis</div>', unsafe_allow_html=True)

        for concept in concepts:
            level = concept.get("mastery_level", "weak")
            css_cls = f"concept-{level}"
            icon = {"strong": "🟢", "moderate": "🟡", "weak": "🔴"}.get(level, "⚪")
            score = concept.get("score", 0)
            max_s = concept.get("max_score", 100)
            pct = (score / max_s * 100) if max_s else 0
            st.markdown(f"""
            <div class="concept-card {css_cls}">
                <h4>{icon} {concept['concept']} — {pct:.0f}% ({score}/{max_s})</h4>
                <p>{concept.get('feedback', 'No feedback available')}</p>
            </div>
            """, unsafe_allow_html=True)

        # ── Strengths & Mistakes ──────────────────────────────
        col_s, col_m = st.columns(2)
        with col_s:
            strengths = result.get("strengths", [])
            if strengths:
                st.markdown("**💪 Strengths**")
                for s in strengths:
                    st.success(f"✅ {s}")
        with col_m:
            mistakes = result.get("recurring_mistakes", [])
            if mistakes:
                st.markdown("**⚠️ Recurring Mistakes**")
                for m in mistakes:
                    st.warning(f"⚠️ {m}")

        # ── Study Plan ────────────────────────────────────────
        st.markdown("---")
        st.markdown(f'<div class="section-title">📅 {plan_days}-Day Personalised Revision Plan</div>', unsafe_allow_html=True)
        study_plan = result.get("study_plan", {})
        days = study_plan.get("days", [])

        if days:
            # Group into weeks of 7
            for week_start in range(0, len(days), 7):
                week_days = days[week_start:week_start + 7]
                week_num = week_start // 7 + 1
                with st.expander(f"📆 Week {week_num}", expanded=(week_num == 1)):
                    cols = st.columns(min(len(week_days), 3))
                    for i, day in enumerate(week_days):
                        with cols[i % 3]:
                            tasks_html = "".join(f"<li>{t}</li>" for t in day.get("tasks", []))
                            resources = day.get("resources", [])
                            res_html = ""
                            if resources:
                                res_html = "<b>Resources:</b><ul>" + "".join(
                                    f'<li><a href="{r.get("url_or_reference","#")}" target="_blank">{r.get("title","")}</a></li>'
                                    for r in resources
                                ) + "</ul>"
                            st.markdown(f"""
                            <div class="day-card">
                                <h5>Day {day['day']} — {day.get('focus', '')}
                                <small>({day.get('duration_hours', 1)}h)</small></h5>
                                <ul>{tasks_html}</ul>
                                {res_html}
                            </div>
                            """, unsafe_allow_html=True)
        else:
            st.info("No study plan generated. Please upload CSV data for a personalized plan.")

        # ── Resources ─────────────────────────────────────────
        st.markdown("---")
        st.markdown('<div class="section-title">📚 Targeted Learning Resources</div>', unsafe_allow_html=True)
        recommendations = result.get("recommendations", {})
        if recommendations:
            for concept_name, recs in recommendations.items():
                with st.expander(f"🔗 Resources for: {concept_name}"):
                    for r in recs:
                        diff_icon = {"beginner": "🟢", "intermediate": "🟡", "advanced": "🔴"}.get(r.get("difficulty", ""), "⚪")
                        st.markdown(f"""
                        <div class="resource-item">
                            {diff_icon} <b>{r.get('title', 'Resource')}</b>
                            [{r.get('type', 'article')}] —
                            <a href="{r.get('url_or_reference', '#')}" target="_blank">Open →</a>
                        </div>
                        """, unsafe_allow_html=True)
        else:
            st.info("Upload CSV data to get targeted resource recommendations.")

        # ── Download plan ─────────────────────────────────────
        plan_text = json.dumps(study_plan, indent=2)
        st.download_button(
            "⬇️ Download Study Plan (JSON)",
            data=plan_text,
            file_name=f"{student_name}_study_plan.json",
            mime="application/json",
        )


# ═══════════════════════════════════════════════════════════════
# PAGE 2 – PROGRESS DASHBOARD
# ═══════════════════════════════════════════════════════════════

elif page == "📊 Progress Dashboard":
    st.markdown('<div class="section-title">📊 Progress Dashboard</div>', unsafe_allow_html=True)

    student_name = st.text_input("Enter Student Name", placeholder="e.g. Arjun Sharma")

    if st.button("Load Progress") and student_name:
        try:
            resp = httpx.get(f"{API}/student/{student_name}/progress", timeout=15)
            if resp.status_code == 404:
                st.warning(f"No data found for '{student_name}'. Analyze an exam first.")
                st.stop()
            resp.raise_for_status()
            progress = resp.json()
            trend = progress.get("trend", {})
            recurring = progress.get("recurring_weak_concepts", [])

            dates  = trend.get("dates", [])
            scores = trend.get("scores", [])

            if not dates:
                st.info("No test attempts found yet. Complete at least one analysis first.")
                st.stop()

            # Score trend chart
            st.markdown("**📈 Score Trend Over Time**")
            fig_trend = go.Figure()
            fig_trend.add_trace(go.Scatter(
                x=dates, y=scores, mode="lines+markers+text",
                text=[f"{s:.0f}%" for s in scores],
                textposition="top center",
                line=dict(color="#4338ca", width=3),
                marker=dict(size=10),
                name="Score %"
            ))
            fig_trend.update_layout(
                yaxis=dict(title="Score %", range=[0, 105]),
                xaxis=dict(title="Test Date"),
                height=350, plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(t=20)
            )
            st.plotly_chart(fig_trend, use_container_width=True)

            # Mastery distribution over time
            st.markdown("**📊 Concept Mastery Distribution Over Tests**")
            fig_dist = go.Figure()
            fig_dist.add_trace(go.Bar(x=dates, y=trend.get("weak_counts", []),     name="Weak",     marker_color="#ef4444"))
            fig_dist.add_trace(go.Bar(x=dates, y=trend.get("moderate_counts", []), name="Moderate", marker_color="#eab308"))
            fig_dist.add_trace(go.Bar(x=dates, y=trend.get("strong_counts", []),   name="Strong",   marker_color="#22c55e"))
            fig_dist.update_layout(
                barmode="stack", height=300,
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(t=10),
                yaxis=dict(title="Concept Count"),
            )
            st.plotly_chart(fig_dist, use_container_width=True)

            # Recurring weak concepts
            if recurring:
                st.markdown("**🔁 Recurring Weak Concepts (Across All Tests)**")
                rec_df = pd.DataFrame(recurring, columns=["concept", "count"])
                fig_rec = px.bar(
                    rec_df, x="count", y="concept",
                    orientation="h",
                    color="count",
                    color_continuous_scale=["#fef2f2", "#ef4444"],
                    labels={"count": "Times Weak", "concept": "Concept"},
                )
                fig_rec.update_layout(height=300, coloraxis_showscale=False,
                                      plot_bgcolor="white", paper_bgcolor="white")
                st.plotly_chart(fig_rec, use_container_width=True)

        except httpx.ConnectError:
            st.error("Backend not reachable. Start with: `uvicorn main:app --reload`")
        except Exception as e:
            st.error(f"Error: {e}")

    # Heatmap section
    st.markdown("---")
    st.markdown('<div class="section-title">🌡️ Latest Exam Heatmap</div>', unsafe_allow_html=True)
    heatmap_name = st.text_input("Student name for heatmap", placeholder="Same name as above", key="heatmap_name")
    if st.button("Load Heatmap") and heatmap_name:
        try:
            resp = httpx.get(f"{API}/student/{heatmap_name}/heatmap", timeout=15)
            if resp.status_code == 404:
                st.warning(f"No data found for '{heatmap_name}'.")
                st.stop()
            resp.raise_for_status()
            data = resp.json()
            heatmap = data.get("heatmap", [])
            if not heatmap:
                st.info("No concept data found.")
            else:
                hm_df = pd.DataFrame(heatmap)
                fig = go.Figure(go.Bar(
                    x=hm_df["concept"],
                    y=hm_df["score_pct"],
                    marker_color=hm_df["color"],
                    text=[f"{p:.1f}%" for p in hm_df["score_pct"]],
                    textposition="outside",
                ))
                fig.update_layout(
                    yaxis=dict(title="Score %", range=[0, 115]),
                    height=380, plot_bgcolor="white", paper_bgcolor="white",
                    margin=dict(t=10)
                )
                fig.add_hline(y=70, line_dash="dash", line_color="#22c55e", annotation_text="Strong (70%)")
                fig.add_hline(y=40, line_dash="dash", line_color="#eab308", annotation_text="Moderate (40%)")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error: {e}")


# ═══════════════════════════════════════════════════════════════
# PAGE 3 – HISTORY
# ═══════════════════════════════════════════════════════════════

elif page == "🗂️ History":
    st.markdown('<div class="section-title">🗂️ Student Test History</div>', unsafe_allow_html=True)

    hist_name = st.text_input("Student Name", placeholder="e.g. Arjun Sharma", key="hist_name")
    if st.button("Load History") and hist_name:
        try:
            resp = httpx.get(f"{API}/student/{hist_name}/history", timeout=15)
            if resp.status_code == 404:
                st.warning(f"No records found for '{hist_name}'.")
                st.stop()
            resp.raise_for_status()
            data = resp.json()
            student = data.get("student", {})
            attempts = data.get("attempts", [])

            st.success(f"**{student.get('name', hist_name)}** — {len(attempts)} test(s) on record")

            if attempts:
                df = pd.DataFrame(attempts)
                # Compute score %
                df["score_pct"] = (df["total_score"] / df["max_score"] * 100).round(1)
                st.dataframe(
                    df[["exam_name", "subject", "score_pct", "total_score", "max_score", "attempted_at"]].rename(columns={
                        "exam_name": "Exam",
                        "subject": "Subject",
                        "score_pct": "Score %",
                        "total_score": "Marks",
                        "max_score": "Max Marks",
                        "attempted_at": "Date",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )
        except httpx.ConnectError:
            st.error("Backend not reachable.")
        except Exception as e:
            st.error(f"Error: {e}")
