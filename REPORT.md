# Cover Page

**Course:** Data Mining  
**Project Title:** DASIS: DDoS Attack-Stage Intelligence System (Attack-Phase Identification Using Hierarchical Clustering)  
**Dataset:** CIC-DDoS2019 (`DrDoS_NTP.csv`)  
**Author(s):** [Your Name / Roll Number]  
**Instructor:** [Instructor Name]  
**Date:** December 2026  

**Live Streamlit Demo Link:** `[INSERT YOUR DEPLOYED STREAMLIT URL HERE, e.g., https://dasis-atlas.streamlit.app]`

> **[IMAGE PLACEMENT: Cover Page QR Code]**  
> - **File:** `figures/streamlit_qr.png` (generate after deployment using `python generate_qr.py "<your-streamlit-url>"`)  
> - **Caption:** Scan to open the live DASIS Temporal Phase Atlas web application.

---

# Abstract

Most DDoS studies only classify network traffic into two groups: normal or attack. That tells us whether an attack happened, but it does not show how the attack traffic changed over time. In this project, we built **DASIS (DDoS Attack-Stage Intelligence System)** to study how DDoS traffic evolves across time. Using the CIC-DDoS2019 `DrDoS_NTP.csv` capture (1,217,007 flow records over 94.5 minutes), we grouped flows into 190 continuous 30-second windows, built a 14-feature Traffic Phase Signature (TPS) for each window, and applied Agglomerative Hierarchical Clustering (Ward linkage, Euclidean distance). Selecting $k = 7$ clusters produced a Silhouette score of 0.4659 and a Davies-Bouldin index of 0.6466. By combining traffic rates, temporal gradients, and timeline position, we identified clear behavioral regimes: low-activity background traffic, a sharp onset spike (+168,573.7 packets/s), a sustained peak (~154,020.6 packets/s), a sharp decline (-77,366.5 packets/s mean), and a post-burst residual tail (~2,718.7 packets/s). An ablation test showed that removing temporal gradients caused the onset, peak, and drop windows to merge into one cluster, proving that rate-change features are essential for tracking attack stages.

---

# 1. Introduction & Problem Statement

In network security, binary classification (normal vs. attack) cannot answer how an attack starts, reaches its peak, and slows down. The goal of DASIS is to test whether unsupervised hierarchical clustering on time-windowed traffic features can reveal meaningful behavioral stages during a DDoS event.

Our pipeline follows a strict, traceable sequence in `DASIS_DrDoS_NTP.ipynb`:
`Raw CSV -> Dataset Audit -> Cleaning & 30s Windows -> TPS Features & Scaling -> Ward Clustering -> Evidence-Based Interpretation -> Evaluation & Temporal Phase Atlas Dashboard`.

To keep the analysis honest and scientifically valid, we enforced three strict rules:
1. **No Label Leakage:** `Label`, `Timestamp`, IP addresses, ports, and `Flow ID` were never given to the clustering algorithm.
2. **Time Windows, Not Isolated Flows:** Attack stages describe periods of time, so flows were aggregated into 30-second windows before clustering.
3. **No Forced Lifecycle:** Cluster numbers (such as Cluster 0 or Cluster 1) have no built-in meaning. Phase names were assigned only after checking traffic profiles and timeline evidence.

---

# 2. Dataset & Feasibility Audit

We used the **CIC-DDoS2019** dataset (`data/DrDoS_NTP.csv`, 615.13 MB) by Sharafaldin et al. (2019). Before building any model, we ran a timestamp and label audit (`dataset_audit.csv`):
- **Total Records:** 1,217,007 flows across 88 columns (0 exact duplicate rows).
- **Time Range:** `2018-12-01 09:17:11` to `2018-12-01 10:51:39` (94.5 minutes), with 0 timestamp parse errors and 0 gaps larger than 30 seconds.
- **Label Breakdown (Evaluation Metadata Only):** 1,202,642 `DrDoS_NTP` flows and 14,365 `BENIGN` flows.
- **Feasibility Finding:** When grouped into 190 windows of 30 seconds each, only 1 window out of 190 had zero `DrDoS_NTP` flows. Low-rate attack flows (13 to 35 flows per window) appear alongside benign traffic outside the main burst. Because pure attack-free pre-attack and post-attack periods are missing, we do **not** claim pure `Normal` or `Recovery` stages. Instead, we study **attack-intensity and background regimes** honestly.

---

# 3. Methodology: Windowing, TPS Features & Clustering

## 3.1 Cleaning & 30-Second Window Aggregation
All flows were sorted by timestamp. Infinite values (`7,046` in `Flow Packets/s` and `7,015` in `Flow Bytes/s`) were replaced with `NaN` and filled using median imputation. Flows were then grouped into **190 contiguous 30-second windows** ($\Delta t = 30\text{s}$).

## 3.2 Traffic Phase Signature (TPS) & Scaling
For each window, we built a **14-feature TPS vector**:
- **Volume & Window Rates:** `flow_count`, `packet_total`, `byte_total`, `packets_per_second`, `bytes_per_second`.
- **Flow & Packet Behavior:** `packet_rate_mean`, `byte_rate_mean`, `packet_length_mean`, `packet_length_std`, `duration_median`, `iat_mean`.
- **Temporal Gradients (change from previous window):** `d_packets_per_second`, `d_bytes_per_second`, `d_flow_count`.

*(TCP flags such as SYN and ACK were excluded because `DrDoS_NTP` is a UDP reflection attack with only 60 SYN and 3,991 ACK flags across 1.2 million flows.)*  
We applied `log1p` to nonnegative features (never to signed gradients) and standardized all 14 features using `StandardScaler`.

## 3.3 Agglomerative Hierarchical Clustering
We used **Agglomerative Hierarchical Clustering** with **Ward linkage** and **Euclidean distance** across candidate cluster counts $k \in \{3, 4, 5, 6, 7\}$:

| $k$ | Silhouette ($\uparrow$) | Davies-Bouldin ($\downarrow$) | Min Cluster Size | Max Cluster Size |
|---:|---:|---:|---:|---:|
| 3 | 0.3972 | 0.8949 | 31 | 104 |
| 4 | 0.4078 | 0.6993 | 1 | 104 |
| 5 | 0.4198 | 0.7166 | 1 | 104 |
| 6 | 0.4345 | 0.7209 | 1 | 64 |
| **7** | **0.4659** | **0.6466** | 1 | 64 |

We selected **$k = 7$** because it achieved the highest Silhouette score (0.4659) and lowest Davies-Bouldin index (0.6466).

> **[IMAGE PLACEMENT: Figure 1 - Dendrogram]**  
> - **File:** `figures/phase3_dendrogram.png`  
> - **Caption:** Figure 1: Ward linkage dendrogram across all 190 time windows showing the selected cut at $k = 7$ (distance = 13.25).

---

# 4. Results & Phase Interpretation

## 4.1 Cluster Profiles & Regime Mapping
Instead of guessing phase names from cluster IDs, we mapped each cluster using its traffic rate, gradient ($\Delta\text{pps}$), and timeline position:

| Cluster | Windows (%) | Mean Packets/s | Mean Flows | Mean $\Delta\text{pps}$ | Assigned Regime (Confidence) |
|---:|---:|---:|---:|---:|---|
| 1, 2, 5 | 159 (83.7%) | 14.9 - 108.3 | 46.7 - 160.3 | -24.3 to +28.1 | Low-Activity Background Regime (medium) |
| 3 | 1 (0.5%) | 168,581.5 | 70,354.0 | +168,573.7 | Burst Onset Spike / Uncertain (medium) |
| 4 | 14 (7.4%) | 154,020.6 | 73,761.8 | +4,882.2 | Peak Attack Regime (high) |
| 0 | 3 (1.6%) | 66,008.8 | 30,091.0 | -77,366.5 | Sharp Decline / Mid-Burst Dip (high/medium) |
| 6 | 13 (6.8%) | 2,718.7 | 609.3 | -293.4 | Post-Burst Residual Decline (high) |

The main attack burst begins suddenly at `10:36:00` (Cluster 3), stays at peak intensity from `10:36:30` to `10:43:30` (Cluster 4, with one mid-burst dip at `10:37:00`), drops sharply at `10:44:00` (Cluster 0), and fades into a residual tail from `10:45:00` to `10:51:30` (Cluster 6).

> **[IMAGE PLACEMENT: Figure 2 - Cluster Behavioral Heatmap]**  
> - **File:** `figures/phase3_cluster_profiles.png`  
> - **Caption:** Figure 2: Mean standardized TPS z-scores for each of the 7 Ward clusters.

## 4.2 Evaluation, Baselines & Gradient Ablation
We compared Ward ($k=7$) against Average linkage, K-Means, and a gradient ablation (Ward without the 3 gradient features) on the exact same 190-window dataset:

| Configuration | Silhouette ($\uparrow$) | Davies-Bouldin ($\downarrow$) | Key Finding |
|---|---:|---:|---|
| **Ward, $k=7$ (Primary, 14 TPS features)** | **0.4659** | **0.6466** | Cleanly separates onset, peak, and sharp decline |
| Average Linkage, $k=7$ | 0.4293 | 0.5121 | Preserves burst vs. background separation |
| K-Means Baseline, $k=7$ | 0.4748 | 0.6453 | Comparable geometry without merge hierarchy |
| Ward, $k=7$ (Ablation: no gradients) | 0.4103 | 0.8768 | Onset, peak, and drop collapse into one cluster |

**Ablation Insight:** Without temporal gradients, `10:36:00` (onset), `10:36:30-10:43:30` (peak), and `10:44:00` (drop) all merge into a single cluster. Including gradients improves cluster separation and lets us tell rising traffic apart from falling traffic.

---

# 5. Temporal Phase Atlas & Streamlit Application

To make the results interactive without using generic KPI cards or fake threat-alert badges, we designed the **Temporal Phase Atlas** (`figures/temporal_phase_atlas.png` and `app.py`). It connects directly to the notebook outputs across 7 clean tabs:
- **Event Spine & Cluster Strip:** Interactive log/linear traffic-rate timeline with a window scrubber.
- **Regime Terrain & Signature:** 2D PCA trajectory (71.46% variance explained: PC1 = 50.18%, PC2 = 21.28%) side-by-side with the selected cluster's z-score profile.
- **Dendrogram, Cluster Profiles, Phase Interpretation, Evaluation & Reproducibility:** Complete tables, sensitivity checks, and automated acceptance test results (`16/16 PASS` for `A01`-`A16`).

> **[IMAGE PLACEMENT: Figure 3 - Temporal Phase Atlas]**  
> - **File:** `figures/temporal_phase_atlas.png`  
> - **Caption:** Figure 3: Unified Temporal Phase Atlas showing the Event Spine, 2D PCA Regime Terrain (71.5% variance), and Ward Dendrogram.

> **[IMAGE PLACEMENT: Figure 4 - Live Streamlit Dashboard (Optional)]**  
> - **File:** `figures/streamlit_ui.png` (take a screenshot of `app.py` running in your browser)  
> - **Caption:** Figure 4: Interactive Temporal Phase Atlas web application built with Streamlit and Plotly.

---

# 6. Limitations & Conclusion

**Limitations:** (1) Pure zero-attack pre-event and post-event intervals are absent in `DrDoS_NTP.csv`, so `Normal` and `Recovery` cannot be proven. (2) Regimes are inferred post-clustering rather than matched against independent 6-phase ground truth labels. (3) The jump at `10:36:00` is instantaneous, so gradual pre-peak escalation does not appear in this capture. (4) DASIS is an offline research prototype, not a live intrusion prevention tool.

**Conclusion:** DASIS demonstrates that Agglomerative Hierarchical Clustering on time-windowed Traffic Phase Signatures can successfully uncover interpretable behavioral regimes in DDoS traffic. By combining volume, rate, size, timing, and temporal gradient features, the system separates burst onset, sustained peak, sharp decline, and post-burst residual traffic in a fully reproducible pipeline.

---

# References

1. Sharafaldin, I., Lashkari, A. H., Hakak, S., & Ghorbani, A. A. (2019). *Developing Realistic Distributed Denial of Service (DDoS) Attack Dataset and Taxonomy.* IEEE 53rd International Carnahan Conference on Security Technology (CIC-DDoS2019).
2. Lee, K., Kim, J., Kwon, K. H., Han, Y., & Kim, S. (2008). *DDoS attack detection method using cluster analysis.* Expert Systems with Applications, 34(3), 1659-1665.
3. Aamir, M., & Ali Zaidi, S. M. (2021). *Clustering based semi-supervised machine learning for DDoS attack classification.* Journal of King Saud University - Computer and Information Sciences, 33(4), 436-446.
