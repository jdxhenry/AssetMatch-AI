"""Streamlit interface for local IT asset reconciliation."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from assetmatch.matching import score_inventory, train_and_evaluate
from assetmatch.review_store import decisions_for_pairs, get_decisions, save_decision
from assetmatch.schema import normalize_records
from assetmatch.synthetic import generate_synthetic_inventory


st.set_page_config(page_title="AssetMatch AI", page_icon="🔎", layout="wide")
st.markdown(
    """
    <style>
    :root {
        --asset-ink: #17243b;
        --asset-muted: #61728b;
        --asset-blue: #2563eb;
        --asset-border: #e2e8f0;
        --asset-canvas: #f4f7fb;
    }

    .stApp {
        background: var(--asset-canvas);
        color: var(--asset-ink);
    }

    [data-testid="stHeader"] {
        background: rgba(244, 247, 251, 0.88);
    }

    .block-container {
        max-width: 1440px;
        padding-top: 2.25rem;
        padding-bottom: 3.5rem;
    }

    h1, h2, h3 {
        color: var(--asset-ink);
        letter-spacing: -0.025em;
    }

    h1 {
        font-weight: 750;
    }

    [data-testid="stCaptionContainer"] {
        color: var(--asset-muted);
    }

    .app-back-link {
        display: inline-flex;
        align-items: center;
        margin-bottom: 1.2rem;
        padding: 0.6rem 0.9rem;
        border: 1px solid #cbd8e8;
        border-radius: 9px;
        background: #ffffff;
        box-shadow: 0 3px 12px rgba(28, 48, 79, 0.05);
        color: #1d416e !important;
        font-size: 0.9rem;
        font-weight: 650;
        text-decoration: none !important;
    }

    .app-back-link:hover {
        border-color: #90a8c7;
        background: #eaf1fa;
        color: #15345a !important;
    }

    .app-back-link:focus-visible {
        outline: 3px solid #93c5fd;
        outline-offset: 2px;
    }

    .app-kicker {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        margin-bottom: 0.3rem;
        color: #35527a;
        font-size: 0.76rem;
        font-weight: 750;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }

    .app-kicker-dot {
        width: 0.55rem;
        height: 0.55rem;
        border-radius: 50%;
        background: #10b981;
        box-shadow: 0 0 0 4px #d1fae5;
    }

    section[data-testid="stSidebar"] {
        border-right: 1px solid #244362;
        background: linear-gradient(165deg, #10243d 0%, #17395c 100%);
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #f1f5fb;
    }

    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #bdcbe0;
    }

    section[data-testid="stSidebar"] [data-testid="stRadio"] label {
        color: #e6edf7;
    }

    section[data-testid="stSidebar"] [data-testid="stSlider"] {
        padding-top: 0.35rem;
        padding-bottom: 0.7rem;
    }

    div[data-testid="stMetric"] {
        min-height: 7rem;
        padding: 1.15rem 1.25rem;
        border: 1px solid var(--asset-border);
        border-radius: 14px;
        background: #ffffff;
        box-shadow: 0 4px 16px rgba(28, 48, 79, 0.045);
    }

    div[data-testid="stMetricLabel"] p {
        color: var(--asset-muted);
        font-size: 0.85rem;
        font-weight: 600;
    }

    div[data-testid="stMetricValue"] {
        color: #15345a;
        font-weight: 750;
    }

    div[data-testid="stTabs"] button[role="tab"] {
        padding: 0.7rem 1rem;
        color: #52627a;
        font-weight: 600;
    }

    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: var(--asset-blue);
    }

    div[data-testid="stAlert"] {
        border-radius: 12px;
        box-shadow: 0 3px 12px rgba(28, 48, 79, 0.035);
    }

    div[data-testid="stDataFrame"] {
        overflow: hidden;
        border: 1px solid var(--asset-border);
        border-radius: 12px;
        background: #ffffff;
    }

    div[data-testid="stDownloadButton"] button {
        min-height: 2.65rem;
        border: 1px solid #cbd8e8;
        border-radius: 9px;
        background: #ffffff;
        color: #1d416e;
        font-weight: 600;
    }

    div[data-testid="stButton"] button[kind="primary"] {
        border: 1px solid #1d4ed8;
        border-radius: 9px;
        background: linear-gradient(115deg, #2563eb, #1749b5);
        color: #ffffff;
        font-weight: 650;
    }

    div[data-testid="stButton"] button:not([kind="primary"]) {
        min-height: 2.7rem;
        border-radius: 9px;
        font-weight: 600;
    }

    div[data-testid="stFileUploader"] {
        padding: 0.5rem;
        border: 1px dashed #9eb4d0;
        border-radius: 12px;
        background: #ffffff;
    }

    @media (max-width: 760px) {
        .block-container {
            padding: 1.25rem 1rem 2rem;
        }

        div[data-testid="stMetric"] {
            min-height: auto;
            padding: 0.9rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    '<a class="app-back-link" href="https://jdxhenry.github.io/AssetMatch-AI/">← Back to project site</a>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="app-kicker"><span class="app-kicker-dot"></span> Asset intelligence workspace</div>',
    unsafe_allow_html=True,
)
st.title("AssetMatch AI")
st.caption("Explainable, human-reviewed inventory reconciliation. Source records are never merged or changed.")


@st.cache_resource
def load_model():
    return train_and_evaluate()


@st.cache_data
def load_demo():
    return generate_synthetic_inventory(asset_count=40, seed=17)


with st.sidebar:
    st.header("Inventory")
    input_mode = st.radio("Choose data", ["Synthetic demo", "Upload CSV files"])
    threshold = st.slider("Recommendation threshold", 0.0, 1.0, 0.5, 0.05)
    neighbors = st.slider("Candidate neighbors per record", 1, 10, 5)
    st.caption("Recommendations prioritize review; they never trigger automatic merges.")

records = None
if input_mode == "Synthetic demo":
    demo = load_demo()
    records = normalize_records(demo.drop(columns=["ground_truth_id"]))
    st.info("Using fictional demo records with hidden labels. No production or employer data is included.")
else:
    st.warning(
        "This app may be hosted on a public service. Do not upload confidential, personal, "
        "or production inventory data. Use fictional or otherwise non-sensitive CSVs only."
    )
    uploads = st.file_uploader(
        "Upload one or more inventory CSV files",
        type=["csv"],
        accept_multiple_files=True,
        help="Use headers such as hostname, serial_number, manufacturer, model, operating_system, and device_type.",
    )
    if uploads:
        frames = []
        for upload in uploads:
            try:
                raw = pd.read_csv(upload, dtype=str, keep_default_na=False)
                frames.append(normalize_records(raw, source_override=upload.name.rsplit(".", 1)[0]))
            except (UnicodeDecodeError, pd.errors.ParserError, ValueError) as error:
                st.error(f"Could not load {upload.name}: {error}")
                st.stop()
        records = pd.concat(frames, ignore_index=True)

if records is None:
    st.info("Upload CSV files to start, or choose the synthetic demo.")
    st.stop()

if records["source"].nunique() < 2:
    st.warning("At least two inventory sources are needed to compare records.")
    st.stop()

classifier, metrics = load_model()
matches = score_inventory(records, classifier=classifier, threshold=threshold, neighbors=neighbors)

tab_overview, tab_review, tab_history, tab_evaluation = st.tabs(
    ["Overview", "Review matches", "Decision history", "Model evaluation"]
)

with tab_overview:
    first, second, third, fourth = st.columns(4)
    first.metric("Inventory records", len(records))
    second.metric("Sources", records["source"].nunique())
    third.metric("Candidate pairs", len(matches))
    fourth.metric(
        "High-confidence recommendations",
        int((matches["match_probability"] >= threshold).sum()) if not matches.empty else 0,
    )
    st.subheader("Inventory by source")
    source_counts = (
        records["source"].value_counts().rename_axis("Source").reset_index(name="Records")
    )
    st.bar_chart(source_counts, x="Source", y="Records", color="#2563eb")
    st.subheader("Candidate pair queue")
    if matches.empty:
        st.info("No cross-source candidate pairs were retrieved.")
    else:
        st.dataframe(
            matches[
                [
                    "source_a",
                    "record_a",
                    "hostname_a",
                    "source_b",
                    "record_b",
                    "hostname_b",
                    "match_probability",
                    "recommendation",
                    "serial_conflict",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download candidate pairs CSV",
            matches.to_csv(index=False).encode("utf-8"),
            file_name="assetmatch_candidates.csv",
            mime="text/csv",
        )
        report = matches.copy()
        decisions = decisions_for_pairs(report["pair_key"].tolist())
        report["analyst_decision"] = report["pair_key"].map(
            lambda pair_key: decisions.get(pair_key, {}).get("decision", "pending")
        )
        report["decided_at"] = report["pair_key"].map(
            lambda pair_key: decisions.get(pair_key, {}).get("decided_at", "")
        )
        st.download_button(
            "Download reconciliation report CSV",
            report.to_csv(index=False).encode("utf-8"),
            file_name="assetmatch_reconciliation_report.csv",
            mime="text/csv",
        )

with tab_review:
    if matches.empty:
        st.info("There are no candidate pairs to review.")
    else:
        choices = matches["pair_key"].tolist()
        selected_key = st.selectbox("Select a candidate pair", choices)
        selected = matches.loc[matches["pair_key"] == selected_key].iloc[0]
        left_column, right_column = st.columns(2)
        with left_column:
            st.markdown(f"#### {selected['source_a']} — {selected['record_a']}")
            st.write(
                {
                    "Hostname": selected["hostname_a"],
                    "Serial": selected["serial_a"],
                    "Manufacturer": selected["manufacturer_a"],
                    "Model": selected["model_a"],
                }
            )
        with right_column:
            st.markdown(f"#### {selected['source_b']} — {selected['record_b']}")
            st.write(
                {
                    "Hostname": selected["hostname_b"],
                    "Serial": selected["serial_b"],
                    "Manufacturer": selected["manufacturer_b"],
                    "Model": selected["model_b"],
                }
            )
        st.metric("Estimated match probability", f"{selected['match_probability']:.1%}")
        if selected["serial_conflict"]:
            st.error("The records contain different non-empty serial numbers. Review carefully.")
        elif selected["exact_serial_match"]:
            st.success("The non-empty serial numbers match.")
        st.caption(
            f"Hostname similarity {selected['hostname_similarity']:.0%} · "
            f"Model similarity {selected['model_similarity']:.0%} · "
            f"TF-IDF cosine similarity {selected['cosine_similarity']:.0%}"
        )
        saved = decisions_for_pairs([selected_key]).get(selected_key)
        if saved:
            st.info(f"Previously {saved['decision']} on {saved['decided_at']}. A new decision will update this pair.")
        confirm_column, reject_column = st.columns(2)
        if confirm_column.button("Confirm same asset", type="primary", use_container_width=True):
            save_decision(selected_key, "confirmed", selected["match_probability"])
            st.success("Decision saved.")
        if reject_column.button("Reject match", use_container_width=True):
            save_decision(selected_key, "rejected", selected["match_probability"])
            st.success("Decision saved.")

with tab_history:
    history = get_decisions()
    if history.empty:
        st.info("No analyst decisions have been saved on this machine yet.")
    else:
        st.dataframe(history, use_container_width=True, hide_index=True)
        st.download_button(
            "Download decision history CSV",
            history.to_csv(index=False).encode("utf-8"),
            file_name="assetmatch_decision_history.csv",
            mime="text/csv",
        )

with tab_evaluation:
    st.caption("Evaluation uses synthetic records only and holds out entire asset identities from training.")
    metric_a, metric_b, metric_c, metric_d = st.columns(4)
    metric_a.metric("Precision", f"{metrics['precision']:.3f}")
    metric_b.metric("Recall", f"{metrics['recall']:.3f}")
    metric_c.metric("F1", f"{metrics['f1']:.3f}")
    metric_d.metric("Candidate retrieval recall", f"{metrics['candidate_recall']:.3f}")
    st.write(
        f"Training assets: {metrics['training_assets']} · Test assets: {metrics['test_assets']} · "
        f"Candidate pairs in test set: {metrics['test_candidate_pairs']}"
    )
    st.write("Confusion matrix (rows: actual non-match/match; columns: predicted non-match/match)")
    st.dataframe(
        pd.DataFrame(
            metrics["confusion_matrix"],
            index=["Actual non-match", "Actual match"],
            columns=["Predicted non-match", "Predicted match"],
        ),
        use_container_width=True,
    )
    st.subheader("Exact serial-number baseline")
    baseline = metrics["exact_serial_baseline"]
    st.write(
        f"Precision {baseline['precision']:.3f} · Recall {baseline['recall']:.3f} · "
        f"F1 {baseline['f1']:.3f} · False positives {baseline['false_positives']}"
    )
    st.write(f"Logistic regression false positives: {metrics['false_positives']}")
    st.warning("Synthetic evaluation is illustrative and does not establish real-world accuracy.")
