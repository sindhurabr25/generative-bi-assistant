# 📊 Generative BI Assistant: Natural Language to SQL & Power BI

An end-to-end **Generative Business Intelligence (BI)** application that lets non-technical stakeholders query a 100,000+ record e-commerce relational database in plain English, view automated visualizations in **Streamlit**, and sync live results directly to **Power BI Desktop** via a dynamic MySQL View.

---
## 🎥 Video Demo

https://github.com/user-attachments/assets/9c32433a-c3dd-4deb-b446-71bc157a0bfe

## 🏗️ System Architecture

```text
[User Prompt (Streamlit UI)] 
       │
       ▼
[Local LLM Engine (Ollama / Llama 3) + Token-Optimized Semantic Map]
       │
       ▼
[Structured JSON Spec (SQL + Chart Type) & MySQL Connector] 
       │
       ├──> [Interactive Data Grid & Auto-Charts (Streamlit)]
       └──> [MySQL: CREATE OR REPLACE VIEW live_ai_view] ──> [Power BI Desktop]
```

### How It Works
1. **Semantic Schema Injection (`data/schema_context.md`):** Injects a compressed Markdown schema map containing table relationships, foreign-key join paths, and business logic rules (e.g., revenue calculation and case-insensitive status filters).
2. **Structured JSON Compilation (`app.py`):** Uses Ollama's native `format="json"` mode to return both the executable MySQL query and a visualization spec (`chart_type`, `x_axis`, `y_axis`).
3. **Live MySQL View Bridge:** Automatically updates a standardized SQL view (`live_ai_view`) in MySQL whenever a query runs, allowing **Power BI Desktop (`Generative_BI_Report.pbix`)** to refresh directly from the database without intermediate CSV files.
4. **Interactive Frontend (`app1.py`):** Renders multi-turn chat history, KPI cards, bar/line charts, and searchable Pandas data grids in Streamlit.

---

## ⚖️ Architectural Trade-offs: Local Ollama vs. Cloud LLM

During system design, both local open-source inference (**Ollama / Llama 3**) and frontier cloud APIs (**Anthropic Claude**) were evaluated. **Ollama** was selected as the primary production engine based on four engineering priorities:

* **Data Privacy & Governance:** Running inference locally ensures proprietary database schemas, table relationships, and business logic never leave the local network—mirroring strict compliance standards in finance, healthcare, and enterprise BI.
* **Zero-Cost Inference & Predictability:** Eliminates recurring per-token API expenses and rate-limit bottlenecks, allowing stakeholders to run unlimited exploratory queries at **\$0 operational cost**.
* **Deterministic Output Guardrails:** Pairs a token-compressed semantic layer (`schema_context.md`) with Ollama's strict JSON output mode and Python validation checks to enforce execution-ready MySQL syntax.
* **Cloud-Ready Modularity:** The LLM routing layer (`generate_sql()` in `app.py`) is fully decoupled from the Streamlit UI and MySQL connector, allowing seamless migration to a frontier cloud API if complex multi-hop subqueries are needed.

---

## 🛠️ Tech Stack
* **AI / LLM Engine:** Ollama (`llama3`) with structured JSON visual routing
* **Database:** MySQL Workbench (`brazile_commerce` / Olist Brazilian E-Commerce dataset)
* **Backend & Data Processing:** Python, `mysql-connector-python`, `pandas`, `python-dotenv`
* **Frontend & BI:** Streamlit & Power BI Desktop (`Generative_BI_Report.pbix`)

---

## 🚀 Local Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/sindhurabr25/generative-bi-assistant.git
   cd generative-bi-assistant
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Create a `.env` file in the root directory with your local MySQL credentials:
   ```text
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   DB_NAME=brazile_commerce
   ```

4. **Pull the local LLM and launch the Streamlit app:**
   ```bash
   ollama pull llama3
   streamlit run app1.py
   ```

5. **Sync Power BI Desktop:**
   Open `Generative_BI_Report.pbix` in Power BI Desktop and click **Refresh** on the Home ribbon after running any prompt in Streamlit to pull the latest results from `live_ai_view`.
