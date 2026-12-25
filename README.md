# DASIS — DDoS Attack-Stage Intelligence System

**Course Project:** Data Mining  
**Topic:** DDoS Attack-Phase Identification Using Hierarchical Clustering  
**Dataset:** CIC-DDoS2019 (`DrDoS_NTP.csv`)  
**Main Notebook:** [DASIS_DrDoS_NTP.ipynb](DASIS_DrDoS_NTP.ipynb)  
**Interactive Dashboard:** [app.py](app.py)

---

## 1. What This Project Is About

Most DDoS projects only do binary classification (normal vs. attack). That tells you *if* an attack happened, not *how* the traffic changed over time.  

In **DASIS**, we take raw network flow records, group them into chronological **30-second time windows**, build a **Traffic Phase Signature (TPS)** for each window, and use **Agglomerative Hierarchical Clustering (Ward linkage)** to discover distinct traffic regimes over time. Then we interpret those clusters using traffic intensity, rate changes (gradients), and timestamps, and visualize everything in an interactive **Temporal Phase Atlas** dashboard.

---

## 2. Step-by-Step Workflow (In Exact Order)

Everything in this repository is connected sequentially from the raw CSV to the final Streamlit UI:

### Step 1: Dataset Audit (`data/DrDoS_NTP.csv` → `dataset_audit.csv`)
- Extracted `DrDoS_NTP.csv` (`615.13 MB`) from `DrDoS_NTP.csv.zip`.
- Audited all **`1,217,007` flow rows** and `88` columns.
- **Time range:** `2018-12-01 09:17:11` to `10:51:39` (~`94.5` minutes), `0` timestamp parse failures, `0` duplicate rows, and `0` capture gaps larger than `30` seconds.
- **Labels (kept strictly for evaluation only):** `1,202,642` `DrDoS_NTP` flows and `14,365` `BENIGN` flows.
- **Important finding:** Only `1` out of `190` windows has zero attack flows (low-rate `DrDoS_NTP` appears alongside `BENIGN` traffic outside the main burst). Because of this, we do **not** fake or claim pure zero-attack `Normal` or `Recovery` stages.

### Step 2: Data Cleaning & 30-Second Window Aggregation
- Parsed timestamps and sorted all flows chronologically.
- Replaced `±inf` values (`7,046` in `Flow Packets/s` and `7,015` in `Flow Bytes/s`) with `NaN` and applied median imputation.
- Aggregated flows into **`190` contiguous 30-second windows**.
- Strictly excluded `Label`, `Timestamp`, IPs, ports, and `Flow ID` from the clustering matrix so there is **zero label leakage**.

### Step 3: Traffic Phase Signature (TPS) & Scaling (`outputs/tps_features_scaled.csv`)
For each 30-second window, we built a **14-feature TPS vector**:
- **Volume & Window Rates:** `flow_count`, `packet_total`, `byte_total`, `packets_per_second`, `bytes_per_second`
- **Per-Flow & Packet Stats:** `packet_rate_mean`, `byte_rate_mean`, `packet_length_mean`, `packet_length_std`, `duration_median`, `iat_mean`
- **Temporal Gradients (change from previous window):** `d_packets_per_second`, `d_bytes_per_second`, `d_flow_count`
*(TCP flags were omitted because `DrDoS_NTP` is UDP-based and only had `60` SYN and `3,991` ACK flags across 1.2M flows.)*  
We applied `log1p` to nonnegative features (never to signed gradients) and standardized everything with `StandardScaler`.

### Step 4: Hierarchical Clustering & Profiling (`outputs/clustered_windows.csv`, `outputs/phase3_cluster_profiles.csv`)
- Ran **Agglomerative Hierarchical Clustering** (`Ward` linkage, `Euclidean` distance) for $k \in \{3, 4, 5, 6, 7\}$.
- Selected **$k = 7$** (Silhouette = **`0.4659`**, Davies–Bouldin = **`0.6466`**) and generated the dendrogram ([figures/phase3_dendrogram.png](figures/phase3_dendrogram.png)).
- Also ran sensitivity checks with `Average` linkage and `10s` windows (`563` windows).

### Step 5: Evidence-Based Phase Interpretation (`outputs/phase_interpretation.csv`, `outputs/phase4_cluster_to_phase.csv`)
We never named clusters by their cluster ID. Instead, we interpreted them using traffic rate, gradient (`Δpps`), persistence, and timeline position:
- **Clusters 1 (`64`), 2 (`55`), 5 (`40`):** `Low-Activity Background Regime` (`15–108 pps`, mixed `BENIGN` + low-rate `DrDoS_NTP`)
- **Cluster 3 (`1` window at `10:36:00`):** `Burst Onset Spike (Transition/Uncertain persistence)` (`168,581.5 pps`, `Δpps = +168,573.7`)
- **Cluster 4 (`14` windows, `10:36:30–10:43:30`):** `Peak Attack Regime` (`~154k pps` mean, `~73.8k` flows/window)
- **Cluster 0 (`3` windows):** `Sharp Decline / Mid-Burst Dip` (`Δpps = -77,366.5` mean, including `10:44:00` drop)
- **Cluster 6 (`13` windows, `10:45:00–10:51:30`):** `Post-Burst Residual Decline` (`~2.7k pps` tail)

### Step 6: Evaluation, Baselines & Ablation (`outputs/evaluation_summary.csv`)
- **Ward (`k=7`, with gradients):** Silhouette = `0.4659`, DBI = `0.6466`
- **Average linkage (`k=7`):** Silhouette = `0.4293`, DBI = `0.5121`
- **K-Means baseline (`k=7`):** Silhouette = `0.4748`, DBI = `0.6453`
- **Gradient Ablation (Ward `k=7`, without gradients):** Silhouette drops to `0.4103`, DBI worsens to `0.8768`, and the onset (`10:36:00`), peak, and drop (`10:44:00`) all collapse into the same cluster—proving that temporal gradients are essential.

### Step 7: Temporal Phase Atlas & Verification (`figures/temporal_phase_atlas.png`, `outputs/phase7_acceptance_tests.csv`)
- Generated the **Temporal Phase Atlas** combining the Event Spine, Cluster Strip, 2D PCA Trajectory (`71.5%` variance explained), and Ward Dendrogram.
- Executed [DASIS_DrDoS_NTP.ipynb](DASIS_DrDoS_NTP.ipynb) top-to-bottom and passed all **`16/16` acceptance tests (`A01`–`A16`)**.

---

## 3. Project Structure

```text
DM Project/
├── data/
│   └── DrDoS_NTP.csv                  # Extracted CIC-DDoS2019 scenario (615.13 MB)
├── outputs/
│   ├── tps_features_scaled.csv        # 190 x 14 scaled TPS matrix
│   ├── clustered_windows.csv          # Windows + Ward cluster IDs
│   ├── phase3_k_comparison.csv        # k = 3..7 Silhouette & DBI table
│   ├── phase3_cluster_profiles.csv    # Per-cluster traffic & gradient stats
│   ├── phase3_sensitivity.csv         # Average linkage & 10s window checks
│   ├── phase_interpretation.csv       # Window-level regime labels & evidence
│   ├── phase4_cluster_to_phase.csv    # Cluster-to-phase mapping & caveats
│   ├── phase6_pca_coords.csv          # 2D PCA coordinates for Regime Terrain
│   ├── phase6_pca_variance.csv        # PCA explained variance percentages
│   ├── evaluation_summary.csv         # Ward vs Average vs K-Means vs Ablation
│   ├── phase5_overclaim_checks.csv    # 7-point validation checklist
│   ├── phase7_acceptance_tests.csv    # A01-A16 automated pass/fail results
│   └── reproducibility_record.txt     # Exact parameters & package versions
├── figures/
│   ├── phase3_dendrogram.png          # Ward dendrogram with k=7 cut line
│   ├── phase3_cluster_profiles.png    # Scaled TPS heatmap by cluster
│   └── temporal_phase_atlas.png       # Unified Temporal Phase Atlas figure
├── dataset_audit.csv                  # Gate 1 audit summary
├── DASIS_DrDoS_NTP.ipynb              # Authoritative end-to-end notebook
├── app.py                             # Interactive Streamlit Temporal Phase Atlas
├── requirements.txt                   # Python dependencies
└── README.md                          # Project guide (this file)
```

---

## 4. How to Run on Any Device (Using a Virtual Environment)

Using a Python virtual environment (`venv`) keeps all packages isolated so the project runs cleanly on any laptop without version conflicts.

### Step 1: Open a Terminal in the Project Folder
Navigate to the `DM Project` folder:
```powershell
cd "path\to\DM Project"
```

### Step 2: Create a Virtual Environment
- **Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv .venv
  ```

### Step 3: Activate the Virtual Environment
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
  *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and then re-run the activation command.)*
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```
You should now see `(.venv)` at the start of your terminal prompt.

### Step 4: Install Dependencies Inside `.venv`
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5: (Optional) Re-Run the Notebook from Scratch
If you want to regenerate all `outputs/` and `figures/` from the dataset on the new device:
1. Make sure `data/DrDoS_NTP.csv` is present (unzip `DrDoS_NTP.csv.zip` into the `data/` folder if needed).
2. Execute the notebook using the `.venv` environment:
   ```powershell
   python -m jupyter nbconvert --to notebook --execute --inplace DASIS_DrDoS_NTP.ipynb
   ```

### Step 6: Launch the Streamlit Dashboard
```powershell
python -m streamlit run app.py --server.port 8501
```
Then open **`http://localhost:8501`** in your browser.  
*(Note: `app.py` reads directly from the validated `outputs/` and `figures/` produced by `DASIS_DrDoS_NTP.ipynb`, so you can also launch the dashboard immediately without re-running the notebook if `outputs/` and `figures/` are already in the folder.)*

---

## 5. References
1. **Sharafaldin, I., Lashkari, A. H., Hakak, S., & Ghorbani, A. A. (2019).** *Developing Realistic Distributed Denial of Service (DDoS) Attack Dataset and Taxonomy.* IEEE 53rd International Carnahan Conference on Security Technology (CIC-DDoS2019).
2. **Lee, K., Kim, J., Kwon, K. H., Han, Y., & Kim, S. (2008).** *DDoS attack detection method using cluster analysis.* Expert Systems with Applications, 34(3), 1659–1665.
3. **Aamir, M., & Ali Zaidi, S. M. (2021).** *Clustering based semi-supervised machine learning for DDoS attack classification.* Journal of King Saud University – Computer and Information Sciences, 33(4), 436–446.
