<p align="center">
  <h1 align="center">🎯 Constituent Risk Mapping Tool</h1>
  <p align="center">
    <strong>A real-time data analytics platform for university advancement offices</strong><br>
    Identify, prioritize, and act on high-risk constituent records — before quarterly review meetings.
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
    <img src="https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
    <img src="https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
    <img src="https://img.shields.io/badge/Plotly-5.18+-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" />
    <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" />
  </p>
</p>

---

## 📌 Problem Statement

University advancement offices manage hundreds of constituent relationships — alumni, donors, prospects, and corporate partners. Before each **quarterly leadership review**, senior staff spend **3+ hours manually** combing through spreadsheets to identify which constituents are at risk of disengagement, lapsed giving, or compliance issues.

This tool **automates that entire workflow** by:

- Scoring every constituent on a **0–100 risk scale** across 5 risk categories
- Classifying constituents into **Critical / High / Medium / Low** tiers
- Matching individuals against **45 real-world risk scenarios**
- Generating **ready-to-present meeting prep reports** with downloadable PDF/CSV

---

## ✨ Key Features

### 📊 Executive Dashboard
A bird's-eye view of organizational risk posture with interactive Plotly visualizations.

- **5 KPI cards** — Total constituents, critical/high risk counts, average risk score, compliance flags
- **Risk Tier Donut Chart** — Visual breakdown with at-risk count in the center
- **Score Distribution Histogram** — With tier threshold markers (Low/Med/High/Crit)
- **Department Risk Heatmap** — See which departments carry the most risk
- **Graduation Decade Analysis** — Risk patterns by alumni class era  
- **Top 10 Table** — Highest-risk constituents with progress bar columns

### 👤 Constituent Risk Profiles
Deep-dive into individual constituent records with full risk analysis.

- **Advanced Filters** — Search by name, department, risk tier, and grad year range
- **Sortable Data Table** — All 120 constituents with progress-bar scoring columns
- **Detail View** — Select any constituent to see:
  - Contact info, giving history, engagement metrics
  - **Radar chart** showing risk breakdown across 5 categories
  - **Matched risk scenarios** with severity badges and category-colored borders

### ⚡ Risk Scenario Explorer
Browse and analyze the full library of 45 risk scenarios.

- **Category KPI Cards** — Scenario counts and weights per risk category
- **Weight Comparison Chart** — Horizontal bar chart ranking categories by severity
- **Impact Analysis** — Top 15 scenarios ranked by how many constituents they affect
- **Browsable Scenario List** — Filter by category, see affected counts and percentages

### 📋 Meeting Prep Report
Auto-generated reports designed for quarterly leadership reviews.

- **Smart Filters** — Pre-filtered to Critical + High risk (customizable)
- **Sort Options** — By risk score, last contact, total giving, or name
- **Report Overview KPIs** — Filtered summary statistics
- **📥 CSV Download** — Full filtered dataset for spreadsheet analysis
- **📄 PDF Download** — Formatted report with executive summary, constituent table, and action items
- **Department Breakdown Chart** — Stacked bar chart by risk tier
- **Prioritized Action Items** — Color-coded recommendations:
  - 🔴 URGENT — Critical-risk constituents needing immediate review
  - 🟠 HIGH PRIORITY — High-risk outreach within 2 weeks
  - 🟡 COMPLIANCE — Data quality flag resolution
  - 🔵 RE-ENGAGE — Constituents with 365+ days since last contact
  - 🟣 LAPSED DONORS — Retention strategy for significant giving history
  - ⚪ POST-MEETING — Record update reminders

### ⚙️ Data Management
Administrative tools for data integrity and risk recalculation.

- **Database Statistics** — Record counts, DB file size, field-level descriptive statistics
- **Edit Records** — Update any constituent's fields with automatic risk recalculation
- **Bulk Recalculate** — Re-run the risk engine across all 120 records with a progress bar
- **Database Reset** — Full reset with confirmation guard (re-seeds sample data)

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                     │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐           │
│  │  Executive  │ │    Risk    │ │  Scenario  │           │
│  │  Dashboard  │ │  Profiles  │ │  Explorer  │           │
│  └────────────┘ └────────────┘ └────────────┘           │
│  ┌────────────┐ ┌────────────┐                          │
│  │  Meeting   │ │    Data    │     Premium Dark Theme    │
│  │   Prep     │ │ Management │     + Plotly Charts       │
│  └────────────┘ └────────────┘                          │
├──────────────────────────────────────────────────────────┤
│                     Risk Engine                          │
│  calculate_risk_score() → classify_risk_tier()          │
│  match_risk_scenarios() → get_risk_summary()            │
├──────────────────────────────────────────────────────────┤
│                   SQLite Database                        │
│  constituents (120 rows)  │  risk_scenarios (45 rows)   │
└──────────────────────────────────────────────────────────┘
```

---

## 🧮 Risk Scoring Algorithm

The engine calculates a **composite risk score (0–100)** using six weighted factors:

| Factor | Weight | Logic |
|--------|--------|-------|
| **Engagement Score** (inverted) | 25% | Lower engagement → higher risk. Score 0 = 100% risk |
| **Last Contact Days** | 20% | Tiered: 365+ days = 100%, 180–365 = 70–100%, scaled down |
| **Gift Frequency** | 15% | 0 gifts = 100% risk, 1–2 = 70%, 3–5 = 40%, 6–10 = 20%, 11+ = 5% |
| **Total Giving** | 15% | $0 = 100% risk, <$500 = 70%, <$5K = 40%, <$25K = 20%, $25K+ = 5% |
| **Compliance Flag** | 15% | Binary: flagged = 100% risk, clear = 0% risk |
| **Last Gift Recency** | 10% | 3+ years = 100%, 2–3 years = 70%, 1–2 years = 40%, scaled |

### Risk Tiers

| Tier | Score Range | Meaning |
|------|-------------|---------|
| 🔴 **Critical** | 75 – 100 | Immediate action required |
| 🟠 **High** | 50 – 74 | Schedule outreach within 2 weeks |
| 🔵 **Medium** | 25 – 49 | Monitor and plan engagement |
| 🟢 **Low** | 0 – 24 | Healthy relationship, maintain stewardship |

---

## 📁 Database Schema

### `constituents` Table (120 Seeded Records)

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Unique identifier |
| `name` | TEXT | Full name (Faker-generated) |
| `department` | TEXT | One of 5 departments |
| `email` | TEXT | Realistic email address |
| `grad_year` | INTEGER | Graduation year (1975–2022) |
| `engagement_score` | INTEGER | 0–100 engagement metric |
| `last_contact_days` | INTEGER | Days since last staff contact (0–900) |
| `gift_count` | INTEGER | Total number of gifts ever made |
| `total_giving` | REAL | Lifetime giving in dollars |
| `last_gift_date` | TEXT | YYYY-MM-DD or NULL |
| `compliance_flag` | INTEGER | 0 (clear) or 1 (flagged) |
| `risk_score` | REAL | Calculated score (0–100) |
| `risk_tier` | TEXT | Critical / High / Medium / Low |

**Departments:** Annual Giving · Alumni Relations · Major Gifts · Planned Giving · Corporate Partnerships

### `risk_scenarios` Table (45 Scenarios)

| Category | Count | Weight | Examples |
|----------|-------|--------|----------|
| **Engagement Risk** | 9 | 7 | No contact in 180+ days, Engagement score below 20, Lapsed major donor |
| **Compliance Risk** | 9 | 9 | Missing primary contact info, GDPR/privacy flag, Deceased flag pending |
| **Giving Risk** | 9 | 8 | Consecutive streak broken, Gift amount declined 50%+, Stopped recurring gift |
| **Communication Risk** | 9 | 6 | Email open rate below 10%, Phone disconnected, Mail returned |
| **Stewardship Risk** | 9 | 5 | No thank-you in 48hrs, Impact report not shared, Volunteer lapsed |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- pip package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/constituent-risk-mapping-tool.git
cd constituent-risk-mapping-tool

# Install dependencies
pip install -r requirements.txt

# Launch the application
streamlit run app.py
```

The database **auto-seeds on first launch** — no manual setup required. Open your browser to `http://localhost:8501`.

### Dependencies

```
streamlit>=1.30.0    # Web application framework
pandas>=2.0.0        # Data manipulation
plotly>=5.18.0       # Interactive visualizations
faker>=22.0.0        # Realistic sample data generation
fpdf2>=2.7.0         # PDF report generation
```

---

## 📂 Project Structure

```
constituent-risk-mapping-tool/
│
├── app.py                          # Main entry point (routing, theme, DB helpers)
├── risk_engine.py                  # Core risk scoring algorithm
├── constituent_risk.db             # SQLite database (auto-created)
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── db/
│   └── setup.py                    # Database creation & seeding script
│
├── views/
│   ├── __init__.py
│   ├── executive_dashboard.py      # KPIs, charts, top-10 table
│   ├── risk_profiles.py            # Search, filters, radar chart, scenarios
│   ├── scenario_explorer.py        # Browse scenarios, impact analysis
│   ├── meeting_prep.py             # Reports, PDF/CSV, action items
│   └── data_management.py          # Edit records, recalculate, reset DB
│
└── .streamlit/
    └── config.toml                 # Dark theme configuration
```

---

## 🎨 Design & UI

The application features a **premium dark theme** with:

- **Gradient sidebar** — Deep purple-to-navy linear gradient
- **Glassmorphic KPI cards** — Subtle borders with hover elevation effects
- **Color-coded risk tiers** — Red (Critical), Orange (High), Blue (Medium), Green (Low)
- **Inter font family** — Google's modern sans-serif for clean typography
- **Smooth gradient buttons** — Purple-to-violet CTA styling
- **Category-colored scenario badges** — Each risk type has a unique accent color
- **Responsive layout** — Full-width with proper column grids

---

## 📊 Sample Data Distribution

The seeding algorithm creates **5 engagement profiles** with realistic distributions:

| Profile | Weight | Engagement | Contact Days | Giving | Compliance Flag |
|---------|--------|-----------|-------------|--------|-----------------|
| Disengaged | 15% | 0–15 | 300–900 | $0–500 | 60% flagged |
| At Risk | 20% | 15–35 | 120–500 | $100–5K | 40% flagged |
| Moderate | 30% | 30–60 | 30–200 | $500–15K | 20% flagged |
| Engaged | 25% | 55–85 | 5–90 | $2K–50K | 10% flagged |
| Highly Engaged | 10% | 80–100 | 0–30 | $10K–250K | 0% flagged |

This produces a realistic bell-curve distribution across all four risk tiers.

---

## 🔧 Customization

### Adjusting Risk Weights
Edit the weight constants in `risk_engine.py` → `calculate_risk_score()`:
```python
score += engagement_risk * 0.25   # Engagement weight
score += contact_risk * 0.20     # Contact recency weight
score += gift_risk * 0.15        # Gift frequency weight
score += giving_risk * 0.15      # Total giving weight
score += compliance_risk * 0.15  # Compliance weight
score += gift_recency_risk * 0.10  # Gift recency weight
```

### Changing Tier Thresholds
Edit `classify_risk_tier()` in `risk_engine.py`:
```python
if score >= 75:    return "Critical"
elif score >= 50:  return "High"
elif score >= 25:  return "Medium"
else:              return "Low"
```

### Adding New Risk Scenarios
Add entries to the `RISK_SCENARIOS` list in `db/setup.py` and add matching logic in `risk_engine.py` → `match_risk_scenarios()`.

### Modifying Sample Data Size
Change the range in `db/setup.py`:
```python
for i in range(1, 121):  # Change 121 to desired count + 1
```

---

## 📈 Key Metrics (Seeded Data)

| Metric | Value |
|--------|-------|
| Total Constituents | 120 |
| Critical Risk | 14 (11.7%) |
| High Risk | 24 (20.0%) |
| Medium Risk | 37 (30.8%) |
| Low Risk | 45 (37.5%) |
| Avg Risk Score | 39.4 |
| Score Range | 4.51 – 95.25 |
| Compliance Flags | 34 (28.3%) |
| Risk Scenarios | 45 across 5 categories |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-risk-category`)
3. Commit your changes (`git commit -m 'Add new risk category'`)
4. Push to the branch (`git push origin feature/new-risk-category`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Built with ❤️ for university advancement offices<br>
  <sub>Streamlit · SQLite · Plotly · Python</sub>
</p>
