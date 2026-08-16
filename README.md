# 🎮 Steam Game Recommendation System (Recommendation btw)

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-blue?style=for-the-badge&logo=vercel)](https://recommendation-btw-sand.vercel.app)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Steam](https://img.shields.io/badge/Steam_API-1b2838?style=for-the-badge&logo=steam&logoColor=white)](https://steamcommunity.com/dev)

> 🌐 **Live Website:** [https://recommendation-btw-sand.vercel.app/](https://recommendation-btw-sand.vercel.app/)  

Production-quality full-stack Steam Game Recommendation System powered by a hybrid machine learning recommender engine (Collaborative Filtering + Content-Based FAISS Embeddings + Playtime Confidence Weighting + Popularity Ranking).

---

## 🌟 Features

- **Live Demo & Recruiter Access**: One-click **Demo Account** access for instant testing of all personalized recommendations without needing a Steam account.
- **Steam OpenID & ID Connect**: Login via official Steam OpenID 2.0 or connect any Steam ID / Vanity handle directly.
- **Automatic Library & Playtime Sync**: Fetches owned games, playtime history, and recent activity via Steam Web API.
- **Hybrid Recommendation Engine**: Combines 4 distinct recommendation signals into a single weighted score with Maximal Marginal Relevance (MMR) diversity re-ranking.
- **Explainable Recommendations**: Every recommendation includes human-readable explanations (*"Because you played Elden Ring"*, *"Matches your interest in Action/RPG games"*).
- **Interactive User Feedback & Wishlist**: Allows users to bookmark games, view insights, and browse catalog recommendations.
- **Catalog Search & Filtering**: Full-text title search with tag filters (441 unique Steam tags), rating filters, and price ranges across 50,000+ games.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    User([Steam User / Recruiter Demo]) -->|1. Steam OpenID or Connect ID| Frontend[React + TypeScript Frontend / Vercel]
    Frontend -->|2. JWT Bearer Token| Backend[FastAPI Backend / Render]
    
    subgraph Backend Services
        Backend --> DB[(Neon PostgreSQL)]
        Backend --> Cache[(Upstash Redis Cache)]
        Backend --> Engine[Hybrid Recommender Engine]
    end
    
    subgraph Recommender Components
        Engine --> CF[Implicit BPR Matrix Factorization]
        Engine --> CB[FAISS Vector Index / Sentence Transformers]
        Engine --> Pop[Popularity & Rating Ranker]
        Engine --> MMR[Maximal Marginal Relevance Diversity]
    end
    
    Engine -->|Enriched Recs + Explanations| Backend
    Backend -->|JSON Response < 50ms| Frontend
```

---

## 🧮 Recommendation Pipeline & Hybrid Scoring Formula

The recommendation engine combines 4 distinct signals:

$$\text{Final Score}(u, i) = w_{\text{CF}} \cdot S_{\text{CF}}(u, i) + w_{\text{CB}} \cdot S_{\text{CB}}(u, i) + w_{\text{playtime}} \cdot S_{\text{playtime}}(i) + w_{\text{pop}} \cdot S_{\text{pop}}(i)$$

Where:
- $w_{\text{CF}} = 0.60$: Collaborative filtering signal (learned user/item latent factors).
- $w_{\text{CB}} = 0.25$: Content-based cosine similarity between user library centroid and game embedding (`sentence-transformers/all-MiniLM-L6-v2`).
- $w_{\text{playtime}} = 0.10$: Confidence weight derived from user playtime:
  $$\text{weight} = 0.6 \cdot \log(1 + \text{hours}) + 0.2 \cdot \text{ownership} + 0.2 \cdot \text{is\_{}recommended}$$
- $w_{\text{pop}} = 0.05$: Log-scaled review count and positive review ratio prior.

### Diversity Re-Ranking (MMR)
To prevent filter bubbles (recommending 20 games of the exact same genre), we apply **Maximal Marginal Relevance (MMR)** using Jaccard dissimilarity across game tag sets:

$$\text{MMR}(i) = \lambda \cdot \text{Score}(i) - (1 - \lambda) \cdot \max_{j \in \text{Selected}} \text{JaccardSim}(\text{Tags}_i, \text{Tags}_j)$$

---

## 📊 Evaluation & Ablation Study

All models are evaluated under a **strict leak-free 5-fold cross-validation protocol** ranking against the full 50,872 game catalog.

### Leak-Free Guarantee
- **No Data Leakage**: Held-out test interactions are withheld *before* matrix factorization or embedding distance calculation.
- **Full-Catalog Ranking**: Recommendations are ranked against all 50,872 games (no 100-sampled-negatives shortcut).
- **Exact Out-of-Sample Split**: Evaluated on 1,472,540 non-overlapping test users.

### 🧪 6-Stage Ablation Study Results (`models/ablation_study_results.json`)

| Model Stage | HitRate@10 | HitRate@20 | Recall@20 | Precision@5 | MAP@20 | NDCG@20 | Coverage | Diversity |
|---|---|---|---|---|---|---|---|---|
| **1. Popularity Baseline** | 0.4% | 1.0% | 0.3% | 0.0% | 0.0002 | 0.0011 | 0.0004 | 1.0000 |
| **2. Content-Based** | 8.4% | 11.4% | 3.6% | 1.0% | 0.0096 | 0.0220 | 0.0475 | 1.0000 |
| **3. Collaborative Filtering (Baseline)** | 11.6% | 16.6% | 5.5% | 1.6% | 0.0172 | 0.0362 | 0.0848 | 1.0000 |
| **4. Collaborative + Content** | 11.4% | 17.8% | 6.3% | 1.6% | 0.0194 | 0.0404 | 0.0843 | 1.0000 |
| **5. Collaborative + Content + Playtime** | 11.4% | 17.8% | 6.3% | 1.6% | 0.0194 | 0.0404 | 0.0843 | 1.0000 |
| **6. Final Hybrid Model** | **12.0%** | **17.2%** | **5.9%** | **1.6%** | **0.0192** | **0.0394** | **0.0828** | **1.0000** |

### 📈 Official 5-Fold Cross-Validation Metrics (`models/cross_validation_results.json`)

| Metric | Mean $\pm$ Std (5 Folds) | Description |
|---|---|---|
| **Hit Rate @ 20** | **$17.32\% \pm 1.53\%$** | Percentage of users with $\ge 1$ relevant game in Top-20 recommendations. |
| **Hit Rate @ 10** | **$12.04\% \pm 1.76\%$** | Percentage of users with $\ge 1$ relevant game in Top-10 recommendations. |
| **Recall @ 20** | **$7.13\% \pm 0.81\%$** | Fraction of user's held-out favorites captured in Top-20. |
| **NDCG @ 20** | **$0.0422 \pm 0.0057$** | Normalized Discounted Cumulative Gain (position-weighted ranking quality). |
| **MAP @ 20** | **$0.0213 \pm 0.0039$** | Mean Average Precision across top 20 positions. |
| **Precision @ 5** | **$1.72\% \pm 0.16\%$** | Fraction of Top-5 recommendations that are hits. |
| **Coverage** | **12.14%** | Percentage of total catalog (50,872 games) actively recommended. |
| **Diversity** | **1.0000** | Pairwise tag dissimilarity within recommendation sets. |

---

## 💻 Local Development Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- Raw dataset files in `data/` ([Kaggle: Steam Games Dataset](https://www.kaggle.com/datasets/antonkozyriev/game-recommendations-on-steam))

### Step 1 — Clone the Repository
```bash
git clone https://github.com/Manav-Arora4/game-recommendation-system.git
cd game-recommendation-system
```

### Step 2 — Set up Python Backend & Dependencies
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r backend/requirements.txt
pip install -r ml/requirements.txt
```

### Step 3 — Environment Variables
Copy the example environment configuration:
```bash
cp .env.example .env
```
Key configuration values:
```env
JWT_SECRET_KEY=your-random-secret-string
STEAM_API_KEY=your_steam_api_key  # Optional: enables real-time Steam sync
```

### Step 4 — Start Backend
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs are available at: `http://localhost:8000/docs`

### Step 5 — Start Frontend
```bash
cd frontend
npm install
npm run dev
```
Application will be available at: `http://localhost:5173`

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
