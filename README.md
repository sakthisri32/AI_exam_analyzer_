# 🎯 ExamGap AI
### AI-Powered Exam Performance Analyzer & Concept Gap Finder

> *College AI Hackathon Project — Education Domain*

---

## 🧠 Problem Statement

Students don't know **which specific concepts** they're weak in after exams. Without targeted feedback, they revise everything broadly and waste time on topics they already know — making their preparation inefficient.

**ExamGap AI** solves this by:
- Analyzing concept-level weaknesses from exam results
- Generating personalized AI-powered revision plans
- Recommending targeted resources for each weak area
- Tracking improvement across multiple test attempts
- Visualizing readiness with an interactive heatmap + recovery predictor

---

## ✨ Features

| Feature | Description |
|---|---|
| 📄 Multi-format Upload | CSV results + image/PDF answer sheets |
| 🤖 AI Concept Analysis | Gemini API → Ollama fallback → safe fallback |
| 🌡️ Readiness Heatmap | Green/Yellow/Red concept mastery visualization |
| 🔮 Recovery Predictor | Ranks weak concepts by ease of recovery |
| 📅 Personalized Plans | 7/14-day AI-generated revision schedules |
| 📚 Resource Engine | Matches weak concepts to curated learning resources |
| 📊 Progress Tracking | Score trends + recurring weak concept detection |
| 🔍 OCR Pipeline | Full image preprocessing for answer sheet extraction |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────┐
│   Streamlit Frontend  (app.py)      │
│   - Upload UI  - Heatmap            │
│   - Study Plan - Progress Charts    │
└────────────────┬────────────────────┘
                 │ HTTP (httpx)
┌────────────────▼────────────────────┐
│   FastAPI Backend  (main.py)        │
│   /api/v1/analyze                   │
│   /api/v1/upload/csv                │
│   /api/v1/upload/file               │
│   /api/v1/student/{name}/...        │
└──┬────────┬──────────┬──────────────┘
   │        │          │
┌──▼──┐  ┌──▼───┐  ┌───▼────────────┐
│ DB  │  │ AI   │  │  Utils         │
│SQLi │  │Layer │  │  csv_parser    │
│ te  │  │Gemini│  │  ocr_processor │
│     │  │→Olla │  │  pdf_extractor │
│     │  │→Fall │  │  recommender   │
└─────┘  └──────┘  │  planner       │
                   │  analytics     │
                   └────────────────┘
```

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/examgap-ai.git
cd examgap-ai
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Tesseract OCR
- **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`
- **macOS:** `brew install tesseract`
- **Windows:** Download from https://github.com/UB-Mannheim/tesseract/wiki

### 5. Configure environment
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 6. Start the backend
```bash
uvicorn main:app --reload --port 8000

```

### 7. Start the frontend (new terminal)
```bash
streamlit run app.py
```

Visit **http://localhost:8501** in your browser.

---

## 🔑 Getting a Gemini API Key

1. Go to https://aistudio.google.com/app/apikey
2. Create a new key (free tier available)
3. Add it to your `.env` file as `GEMINI_API_KEY=your_key_here`

The app works **without a Gemini key** using Ollama or built-in fallback logic.

---

## 📁 Project Structure

```
examgap_ai/
├── app.py                  # Streamlit frontend
├── main.py                 # FastAPI backend entry
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── config/
│   └── settings.py         # All config + env vars
│
├── api/
│   └── routes.py           # FastAPI endpoints
│
├── services/
│   ├── ai_service.py       # Central AI manager (failover)
│   ├── gemini_service.py   # Gemini API wrapper
│   └── ollama_service.py   # Ollama local LLM wrapper
│
├── utils/
│   ├── logger.py           # Rotating file + console logger
│   ├── csv_parser.py       # Flexible CSV parsing
│   ├── ocr_processor.py    # Image OCR pipeline
│   ├── pdf_extractor.py    # PDF text extraction
│   ├── recommender.py      # Concept → resource matching
│   ├── planner.py          # Study plan builder
│   ├── analytics.py        # Progress + heatmap analytics
│   └── validators.py       # Input validation
│
├── database/
│   └── db.py               # SQLite schema + CRUD
│
├── data/
│   ├── resources.csv       # Resource dataset (50+ entries)
│   └── sample_exam.csv     # Demo CSV for testing
│
├── logs/                   # Auto-created, gitignored
├── uploads/                # Auto-created, gitignored
│
└── tests/
    ├── test_csv_parser.py
    ├── test_recommender.py
    ├── test_db.py
    ├── test_ai_service.py
    ├── test_analytics.py
    └── test_api.py
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🔄 AI Failover Logic

```
User Request
     │
     ▼
┌─────────────┐   success   ┌──────────────┐
│  Gemini API │────────────►│   Return     │
└─────┬───────┘             │   Result     │
      │ fail                └──────────────┘
      ▼
┌─────────────┐   success   ┌──────────────┐
│   Ollama    │────────────►│   Return     │
│  (local)    │             │   Result     │
└─────┬───────┘             └──────────────┘
      │ fail
      ▼
┌─────────────────────────────────────────┐
│  Safe Fallback (score-based analysis)   │
│  User still gets output — no crash      │
└─────────────────────────────────────────┘
```

---

## 📊 Sample CSV Format

```csv
topic,marks,max_marks
Algebra,18,25
Calculus,8,25
Trigonometry,22,25
Statistics,10,25
Probability,12,25
```

The parser also accepts column aliases: `concept`, `score`, `total`, `percentage`, etc.

---

## 📝 API Documentation

Once backend is running, visit:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🏆 Innovation: Exam Readiness Heatmap + Smart Recovery Predictor

The standout feature visualizes concept mastery as:
- 🟢 **Green** = Strong (≥70%)
- 🟡 **Yellow** = Moderate (40–70%)
- 🔴 **Red** = Weak (<40%)

The **Smart Recovery Predictor** ranks weak concepts by how quickly they can be recovered:
- **Recoverable** = concept has partial understanding and can be reinforced quickly
- **High Risk** = fundamental gap requiring extended study

This gives students a **strategic study sequence**, not just a list of weaknesses.

---

## 👥 Team

Built for [Hackathon Name] — Education AI Track

---

## 📄 License

MIT License — free to use, modify, and distribute.
