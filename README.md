# 🧹 LLM Training Data Cleaner

A professional-grade Python tool that **cleans**, **validates**, and **structures** messy LLM-generated training data — transforming chaotic outputs into high-quality, model-ready datasets.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![Tests](https://img.shields.io/badge/Tests-32+-green?logo=pytest)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎯 What It Does

LLM training data is often messy — malformed JSON, duplicate entries, missing fields, invalid formats. This tool automates the entire cleanup process:

| Step | Action |
|------|--------|
| **Parse** | Read messy JSON, JSONL, or mixed text+JSON files |
| **Clean** | Fix encoding, normalize whitespace, fill missing values |
| **Validate** | Check schemas + regex validation for emails, dates, phones |
| **Deduplicate** | Remove duplicates via SHA-256 content hashing |
| **Export** | Output clean CSV, JSON, validation report, and error log |

---

## 📁 Project Structure

```
LLM_Training_Data_Cleaner/
├── raw_data/
│   └── messy_llm_output.json      # 50+ messy sample records
├── output/                         # Generated at runtime
│   ├── clean_data.csv
│   ├── clean_data.json
│   ├── validation_report.txt
│   └── error_log.txt
├── schemas/
│   └── training_data_schema.json   # JSON Schema definition
├── src/
│   ├── parser.py                   # Multi-strategy JSON parser
│   ├── validator.py                # Schema + regex validation
│   ├── deduplicator.py             # SHA-256 deduplication
│   ├── cleaner.py                  # Normalization & defaults
│   └── pipeline.py                 # Workflow orchestrator
├── tests/                          # 32+ pytest tests
│   ├── test_parser.py
│   ├── test_validator.py
│   ├── test_deduplicator.py
│   └── test_pipeline.py
├── main.py                         # CLI entry point
├── requirements.txt
├── PROJECT_GUIDE.txt               # Beginner-friendly guide
└── .gitignore
```

---

## 🚀 Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/LLM_Training_Data_Cleaner.git
cd LLM_Training_Data_Cleaner

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 💻 Usage

### Basic (uses default paths)
```bash
python main.py
```

### Custom paths
```bash
python main.py --input raw_data/messy_llm_output.json --output output/ --schema schemas/training_data_schema.json
```

### With verbose logging
```bash
python main.py -v
```

### All CLI options
```bash
python main.py --help
```

---

## 📊 Before vs. After

### ❌ Before (Messy Raw Data)
```json
{
  "id": null,
  "instruction": "Explain    the   concept    of     recursion",
  "input": null,
  "output": "Recursion   is when    a function   calls   itself",
  "category": "  QA  ",
  "metadata": {
    "author_email": "not-a-valid-email",
    "created_date": "15-03-2024",
    "phone": "abc-def-ghij"
  }
}
```

### ✅ After (Cleaned Output)
```json
{
  "id": "a3f2c1b8",
  "instruction": "Explain the concept of recursion",
  "input": "",
  "output": "Recursion is when a function calls itself",
  "category": "qa",
  "metadata": {
    "author_email": "not-a-valid-email",
    "created_date": "15-03-2024",
    "phone": "abc-def-ghij",
    "source": "",
    "quality_score": 0.0
  }
}
```

> **Note**: Invalid emails/dates/phones are preserved in the output but flagged in `validation_report.txt` and `error_log.txt`.

---

## 🧪 Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run a specific test file
python -m pytest tests/test_parser.py -v

# Run with coverage
python -m pytest tests/ -v --tb=short
```

---

## 📋 Output Files

| File | Description |
|------|-------------|
| `clean_data.csv` | Cleaned data in CSV format (metadata flattened) |
| `clean_data.json` | Cleaned data in structured JSON format |
| `validation_report.txt` | Summary: total records, duplicates removed, success rate |
| `error_log.txt` | Detailed log of every error and warning per record |

---

## 🔧 How It Works

1. **Parsing** → Tries JSON array → JSONL → regex extraction → malformed JSON repair
2. **Cleaning** → Normalizes whitespace, fixes encoding, fills defaults, maps categories
3. **Validation** → JSON Schema check + regex validation (email, date, phone)
4. **Deduplication** → SHA-256 hash of instruction+output content
5. **Export** → Writes CSV, JSON, report, and error log

---

## 🚀 Pushing to GitHub

```bash
# Initialize a new git repository
git init

# Add all files
git add .

# Create your first commit
git commit -m "Initial commit: LLM Training Data Cleaner"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/<your-username>/LLM_Training_Data_Cleaner.git

# Rename default branch to main
git branch -M main

# Push to GitHub
git push -u origin main
```

### What each command does:
| Command | Purpose |
|---------|---------|
| `git init` | Initialize an empty Git repository in the current directory |
| `git add .` | Stage all files for the next commit |
| `git commit -m "..."` | Save a snapshot of all staged changes with a message |
| `git remote add origin <url>` | Link your local repo to the GitHub remote |
| `git branch -M main` | Rename the current branch to `main` |
| `git push -u origin main` | Upload your commits to GitHub |

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
