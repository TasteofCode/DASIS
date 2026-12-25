import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="DASIS | Temporal Phase Atlas",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0f14;
        color: #c9d1d9;
    }
    [data-testid="stSidebar"] { display: none; }
    header[data-testid="stHeader"] {
        background: rgba(11, 15, 20, 0.85);
        height: 2.2rem;
    }
    .block-container {
        padding-top: 2.5rem;
        padding-bottom: 1.5rem;
        padding-left: 2.0rem;
        padding-right: 2.0rem;
        max-width: 1480px;
    }
    .atlas-header {
        background: linear-gradient(90deg, #131922 0%, #0f141b 100%);
        border: 1px solid #262f3d;
        border-left: 3px solid #58a6ff;
        border-radius: 6px;
        padding: 12px 18px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
    }
    .atlas-title {
        color: #f0f6fc;
        font-size: 1.18rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        margin: 0;
    }
    .header-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }
    .h-pill {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.76rem;
        color: #c9d1d9;
        background-color: #0b0f14;
        border: 1px solid #262f3d;
        border-radius: 4px;
        padding: 3px 9px;
    }
    .section-hdr {
        color: #f0f6fc;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 4px 0 8px 0;
        padding-bottom: 5px;
        border-bottom: 1px solid #21262d;
    }
    .panel-card {
        background-color: #131922;
        border: 1px solid #262f3d;
        border-radius: 6px;
        padding: 12px 16px;
        margin-top: 8px;
        margin-bottom: 10px;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 10px;
    }
    .tag-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 4px;
        font-size: 0.78rem;
        font-weight: 600;
        border: 1px solid #30363d;
        background-color: #1c232e;
        color: #f0f6fc;
    }
    .telemetry-grid {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 10px;
    }
    .telemetry-cell {
        background-color: #0b0f14;
        border: 1px solid #21262d;
        border-radius: 5px;
        padding: 8px 10px;
    }
    .t-label {
        font-size: 0.70rem;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 2px;
    }
    .t-val {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.88rem;
        color: #f0f6fc;
        font-weight: 600;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid #21262d;
        margin-bottom: 14px;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #131922;
        border: 1px solid #262f3d;
        border-bottom: none;
        border-radius: 6px 6px 0 0;
        padding: 7px 14px;
        color: #8b949e;
        font-size: 0.84rem;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1c232e !important;
        color: #f0f6fc !important;
        border-color: #58a6ff !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

CLUSTER_COLORS = {
    0: "#d29922",
    1: "#58a6ff",
    2: "#3fb950",
    3: "#bc8cff",
    4: "#f78166",
    5: "#79c0ff",
    6: "#ffa657",
}


@st.cache_data
def load_notebook_artifacts():
    audit = pd.read_csv("dataset_audit.csv").iloc[0]
    pi = pd.read_csv("outputs/phase_interpretation.csv")
    pi["window_start_dt"] = pd.to_datetime(pi["window_start"])
    pca_df = pd.read_csv("outputs/phase6_pca_coords.csv")
    pca_var = pd.read_csv("outputs/phase6_pca_variance.csv").iloc[0]
    pi["pca1"] = pca_df["pca1"]
    pi["pca2"] = pca_df["pca2"]
    tps_scaled = pd.read_csv("outputs/tps_features_scaled.csv")
    profiles = pd.read_csv("outputs/phase3_cluster_profiles.csv")
    k_comp = pd.read_csv("outputs/phase3_k_comparison.csv")
    sens = pd.read_csv("outputs/phase3_sensitivity.csv")
    c2p = pd.read_csv("outputs/phase4_cluster_to_phase.csv")
    eval_sum = pd.read_csv("outputs/evaluation_summary.csv")
    overclaim = pd.read_csv("outputs/phase5_overclaim_checks.csv")
    acc = pd.read_csv("outputs/phase7_acceptance_tests.csv")
    with open("outputs/reproducibility_record.txt", "r", encoding="utf-8") as f:
        repro = f.read()
    return audit, pi, pca_var, tps_scaled, profiles, k_comp, sens, c2p, eval_sum, overclaim, acc, repro


(
    audit, pi, pca_var, tps_scaled, profiles, k_comp,
    sens, c2p, eval_sum, overclaim, acc, repro
) = load_notebook_artifacts()


@st.dialog("DASIS: Temporal Phase Atlas")
def show_intro_popup():
    st.markdown(
        f"""
**DDoS Attack-Phase Identification Using Hierarchical Clustering**

- **Dataset:** CIC-DDoS2019 (`DrDoS_NTP.csv`, {int(audit['rows']):,} flows -> {len(pi)} x 30s windows)
- **Method:** Ward Hierarchical Clustering (`k=7`, Silhouette `0.4659`, DBI `0.6466`) on 14-feature Traffic Phase Signatures
- **Workspace:** Use the 7 tabs to inspect the Event Spine, 2D PCA Regime Terrain, Dendrogram, Cluster Profiles, Phase Mapping, Evaluation, and Reproducibility
        """
    )
    if st.button("Open Atlas", width="stretch"):
        st.rerun()


if "intro_shown" not in st.session_state:
    st.session_state["intro_shown"] = True
    show_intro_popup()


def render_window_telemetry(sel_row, idx):
    cid = int(sel_row["cluster_id"])
    st.markdown(
        f"""
        <div class="panel-card">
          <div class="badge-row">
            <span class="tag-pill">Window {idx} · {sel_row['window_start_dt'].strftime('%H:%M:%S')}</span>
            <span class="tag-pill" style="border-color:{CLUSTER_COLORS[cid]}; color:{CLUSTER_COLORS[cid]};">Cluster {cid}</span>
            <span class="tag-pill">{sel_row['assigned_regime']}</span>
            <span class="tag-pill">{sel_row['interpretation_confidence']}</span>
          </div>
          <div class="telemetry-grid">
            <div class="telemetry-cell"><div class="t-label">Packet Rate</div><div class="t-val">{sel_row['packets_per_second']:,.1f} pps</div></div>
            <div class="telemetry-cell"><div class="t-label">Byte Rate</div><div class="t-val">{sel_row['bytes_per_second']:,.1f} B/s</div></div>
            <div class="telemetry-cell"><div class="t-label">Flow Count</div><div class="t-val">{int(sel_row['flow_count']):,}</div></div>
            <div class="telemetry-cell"><div class="t-label">Gradient (Δpps)</div><div class="t-val">{sel_row['d_packets_per_second']:+,.1f}</div></div>
            <div class="telemetry-cell"><div class="t-label">Eval Labels</div><div class="t-val">{int(sel_row['benign_count']):,} B / {int(sel_row['attack_count']):,} A</div></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- COMPACT HEADER ---
st.markdown(
    f"""
    <div class="atlas-header">
      <div class="atlas-title">DASIS: TEMPORAL PHASE ATLAS</div>
      <div class="header-pills">
        <span class="h-pill">CIC-DDoS2019 · DrDoS_NTP</span>
        <span class="h-pill">{int(audit['rows']):,} flows</span>
        <span class="h-pill">{len(pi)} × 30s windows</span>
        <span class="h-pill">Ward · k=7</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- 7 FOCUSED TABS ---
(
    tab_spine,
    tab_pca_sig,
    tab_dendro,
    tab_profiles,
    tab_phases,
    tab_eval,
    tab_repro,
) = st.tabs([
    "Event Spine",
    "Regime Terrain & Signature",
    "Dendrogram & Selection",
    "Cluster Profiles",
    "Phase Interpretation",
    "Evaluation",
    "Reproducibility",
])

# Shared interactive window selection state via session_state or widget keys
default_idx = int(pi.index[pi["cluster_id"] == 3][0]) if (pi["cluster_id"] == 3).any() else 0

# ==============================================================================
# TAB 1: EVENT SPINE
# ==============================================================================
with tab_spine:
    c1, c2, c3 = st.columns([3.0, 1.3, 1.0], gap="medium")
    with c1:
        selected_idx = st.slider("Window", 0, len(pi) - 1, default_idx, format="Window %d", key="spine_win")
    with c2:
        highlight_cluster = st.selectbox(
            "Cluster", ["All"] + [f"Cluster {c}" for c in sorted(pi["cluster_id"].unique())], key="spine_cl"
        )
    with c3:
        y_scale = st.radio("Scale", ["Log", "Linear"], horizontal=True, index=0, key="spine_scale")

    sel_row = pi.iloc[selected_idx]
    active_cid = None if highlight_cluster == "All" else int(highlight_cluster.split()[-1])

    fig_spine = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.78, 0.22])
    fig_spine.add_trace(
        go.Scatter(
            x=pi["window_start_dt"], y=pi["packets_per_second"],
            mode="lines", line=dict(color="#6e7681", width=1.2), name="Packets/s", hoverinfo="skip"
        ),
        row=1, col=1
    )
    for cid, grp in pi.groupby("cluster_id"):
        opacity = 0.95 if (active_cid is None or active_cid == cid) else 0.20
        fig_spine.add_trace(
            go.Scatter(
                x=grp["window_start_dt"], y=grp["packets_per_second"],
                mode="markers", marker=dict(color=CLUSTER_COLORS[cid], size=7, opacity=opacity),
                name=f"C{cid} ({len(grp)})",
                customdata=np.stack([grp["assigned_regime"], grp["flow_count"], grp["d_packets_per_second"]], axis=-1),
                hovertemplate="<b>%{x|%H:%M:%S}</b> | C" + str(cid) + "<br>%{y:,.1f} pps | %{customdata[1]:,} flows<extra></extra>",
            ),
            row=1, col=1
        )
    fig_spine.add_vline(x=sel_row["window_start_dt"], line_width=1.5, line_dash="dash", line_color="#f0f6fc")
    fig_spine.add_trace(
        go.Scatter(
            x=[sel_row["window_start_dt"]], y=[sel_row["packets_per_second"]],
            mode="markers", marker=dict(color="rgba(0,0,0,0)", size=15, line=dict(color="#f0f6fc", width=2.2)),
            showlegend=False, hoverinfo="skip"
        ),
        row=1, col=1
    )
    fig_spine.add_trace(
        go.Bar(
            x=pi["window_start_dt"], y=np.ones(len(pi)),
            marker=dict(
                color=[CLUSTER_COLORS[c] for c in pi["cluster_id"]],
                opacity=[0.95 if (active_cid is None or active_cid == c) else 0.22 for c in pi["cluster_id"]],
                line=dict(width=0),
            ),
            width=30000, showlegend=False,
            customdata=np.stack([pi["cluster_id"], pi["assigned_regime"]], axis=-1),
            hovertemplate="%{x|%H:%M:%S} | C%{customdata[0]}: %{customdata[1]}<extra></extra>"
        ),
        row=2, col=1
    )
    fig_spine.update_yaxes(type="log" if y_scale == "Log" else "linear", title_text="Packets / s", gridcolor="#1f2733", row=1, col=1)
    fig_spine.update_yaxes(showticklabels=False, title_text="Cluster", range=[0, 1], row=2, col=1)
    fig_spine.update_xaxes(gridcolor="#1f2733", tickformat="%H:%M")
    fig_spine.update_layout(
        template="plotly_dark", paper_bgcolor="#131922", plot_bgcolor="#0b0f14",
        height=410, margin=dict(l=60, r=20, t=40, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=10)),
        barmode="overlay",
    )
    st.plotly_chart(fig_spine, width="stretch")
    render_window_telemetry(sel_row, selected_idx)

# ==============================================================================
# TAB 2: REGIME TERRAIN & SIGNATURE
# ==============================================================================
with tab_pca_sig:
    p1, p2 = st.columns([3.0, 1.3], gap="medium")
    with p1:
        pca_idx = st.slider("Window", 0, len(pi) - 1, default_idx, format="Window %d", key="pca_win")
    with p2:
        pca_cl = st.selectbox(
            "Cluster", ["All"] + [f"Cluster {c}" for c in sorted(pi["cluster_id"].unique())], key="pca_cl"
        )

    pca_row = pi.iloc[pca_idx]
    pca_cid = int(pca_row["cluster_id"])
    pca_active = None if pca_cl == "All" else int(pca_cl.split()[-1])

    col_pca, col_sig = st.columns([1.05, 1.0], gap="medium")
    with col_pca:
        st.markdown(f'<div class="section-hdr">2D PCA Trajectory ({pca_var["total_var_pct"]:.1f}% var.)</div>', unsafe_allow_html=True)
        fig_pca = go.Figure()
        fig_pca.add_trace(
            go.Scatter(x=pi["pca1"], y=pi["pca2"], mode="lines", line=dict(color="#6e7681", width=0.9), opacity=0.45, name="Path", hoverinfo="skip")
        )
        for cid, grp in pi.groupby("cluster_id"):
            opacity = 0.92 if (pca_active is None or pca_active == cid) else 0.18
            fig_pca.add_trace(
                go.Scatter(
                    x=grp["pca1"], y=grp["pca2"], mode="markers",
                    marker=dict(color=CLUSTER_COLORS[cid], size=8, opacity=opacity), name=f"C{cid}",
                    customdata=np.stack([grp["window_start_dt"].dt.strftime("%H:%M:%S"), grp["assigned_regime"]], axis=-1),
                    hovertemplate="<b>%{customdata[0]}</b> | C" + str(cid) + "<br>PC1=%{x:.2f}, PC2=%{y:.2f}<extra></extra>"
                )
            )
        fig_pca.add_trace(
            go.Scatter(
                x=[pca_row["pca1"]], y=[pca_row["pca2"]], mode="markers",
                marker=dict(color="rgba(0,0,0,0)", size=16, line=dict(color="#f0f6fc", width=2.4)),
                showlegend=False, hoverinfo="skip"
            )
        )
        fig_pca.update_layout(
            xaxis_title=f"PC1 ({pca_var['pc1_var_pct']:.1f}%)",
            yaxis_title=f"PC2 ({pca_var['pc2_var_pct']:.1f}%)",
            template="plotly_dark", paper_bgcolor="#131922", plot_bgcolor="#0b0f14",
            height=400, margin=dict(l=50, r=20, t=40, b=40),
            xaxis=dict(gridcolor="#1f2733"), yaxis=dict(gridcolor="#1f2733"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=10)),
        )
        st.plotly_chart(fig_pca, width="stretch")

    with col_sig:
        st.markdown(f'<div class="section-hdr">Cluster {pca_cid} Signature (Mean Z-Score)</div>', unsafe_allow_html=True)
        tps_with_cid = tps_scaled.copy()
        tps_with_cid["cluster_id"] = pi["cluster_id"].values
        cluster_z = tps_with_cid[tps_with_cid["cluster_id"] == pca_cid].drop(columns=["cluster_id"]).mean()
        fig_prof = go.Figure(
            go.Bar(
                x=cluster_z.values, y=cluster_z.index, orientation="h",
                marker=dict(color=CLUSTER_COLORS[pca_cid], opacity=0.9),
                hovertemplate="%{y}: %{x:+.2f} z<extra></extra>",
            )
        )
        fig_prof.add_vline(x=0, line_color="#8b949e", line_width=1)
        fig_prof.update_layout(
            xaxis_title="Z-Score", template="plotly_dark", paper_bgcolor="#131922", plot_bgcolor="#0b0f14",
            height=400, margin=dict(l=145, r=20, t=20, b=40),
            xaxis=dict(gridcolor="#1f2733"), yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_prof, width="stretch")

    render_window_telemetry(pca_row, pca_idx)

# ==============================================================================
# TAB 3: DENDROGRAM & SELECTION
# ==============================================================================
with tab_dendro:
    d_left, d_right = st.columns([1.25, 1.0], gap="medium")
    with d_left:
        st.markdown('<div class="section-hdr">Ward Dendrogram (190 Windows)</div>', unsafe_allow_html=True)
        if os.path.exists("figures/phase3_dendrogram.png"):
            st.image("figures/phase3_dendrogram.png", width="stretch")
    with d_right:
        st.markdown('<div class="section-hdr">Candidate k Selection (k = 3..7)</div>', unsafe_allow_html=True)
        st.dataframe(k_comp, width="stretch", hide_index=True)
        st.markdown('<div class="section-hdr" style="margin-top:14px;">Sensitivity Checks</div>', unsafe_allow_html=True)
        st.dataframe(sens, width="stretch", hide_index=True)

# ==============================================================================
# TAB 4: CLUSTER PROFILES
# ==============================================================================
with tab_profiles:
    st.markdown('<div class="section-hdr">Standardized Cluster Profile Table</div>', unsafe_allow_html=True)
    st.dataframe(profiles, width="stretch", hide_index=True)
    st.markdown('<div class="section-hdr" style="margin-top:14px;">Cluster Behavioral Heatmap</div>', unsafe_allow_html=True)
    if os.path.exists("figures/phase3_cluster_profiles.png"):
        st.image("figures/phase3_cluster_profiles.png", width="stretch")

# ==============================================================================
# TAB 5: PHASE INTERPRETATION
# ==============================================================================
with tab_phases:
    st.markdown('<div class="section-hdr">Cluster-to-Phase Mapping</div>', unsafe_allow_html=True)
    st.dataframe(c2p, width="stretch", hide_index=True)

    st.markdown('<div class="section-hdr" style="margin-top:12px;">Chronological Window Log</div>', unsafe_allow_html=True)
    regime_filter = st.multiselect(
        "Filter Regime", options=sorted(pi["assigned_regime"].unique()), default=sorted(pi["assigned_regime"].unique())
    )
    filtered_pi = pi[pi["assigned_regime"].isin(regime_filter)]
    st.dataframe(
        filtered_pi[[
            "window_start", "cluster_id", "flow_count", "packets_per_second",
            "d_packets_per_second", "benign_count", "attack_count",
            "assigned_regime", "interpretation_confidence"
        ]],
        width="stretch",
        hide_index=True,
        height=380,
    )

# ==============================================================================
# TAB 6: EVALUATION
# ==============================================================================
with tab_eval:
    st.markdown('<div class="section-hdr">Metrics, Baselines & Gradient Ablation</div>', unsafe_allow_html=True)
    st.dataframe(eval_sum, width="stretch", hide_index=True)

    st.markdown('<div class="section-hdr" style="margin-top:14px;">Overclaiming Validation Checklist</div>', unsafe_allow_html=True)
    st.dataframe(overclaim, width="stretch", hide_index=True)

# ==============================================================================
# TAB 7: REPRODUCIBILITY
# ==============================================================================
with tab_repro:
    r_left, r_right = st.columns([1.1, 1.0], gap="medium")
    with r_left:
        st.markdown('<div class="section-hdr">Acceptance Tests (A01–A16)</div>', unsafe_allow_html=True)
        st.dataframe(acc[["ID", "Test", "Status"]], width="stretch", hide_index=True, height=460)
    with r_right:
        st.markdown('<div class="section-hdr">Reproducibility Record</div>', unsafe_allow_html=True)
        st.code(repro, language="text")
