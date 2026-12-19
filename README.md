# Text-to-SQL Analytics Assistant



Ask questions about e-commerce data in plain English and get SQL, a chart and a short summary back.



**Live demo: https://text-to-sql-assistant-hmefu8azm4uorxfs6voy6e.streamlit.app/**



Built on the Brazilian E-Commerce dataset by Olist (about 100k orders, 8 tables).



## What it does



1. You type a question, such as "Do late deliveries get lower review scores?"

2. An LLM (Google Gemini) writes a DuckDB SQL query using a documented schema and business glossary.

3. A safety guard checks the query: SELECT only, one statement, no file access, row limit.

4. The query runs on a read-only database. If it errors, the error is sent back to the LLM for one automatic retry.

5. The app shows a summary, an auto-selected chart, the result table, and the generated SQL.



```mermaid

flowchart LR

&#x20;   A[User question] --> B[Gemini + schema and glossary]

&#x20;   B --> C[SQL safety guard]

&#x20;   C -->|blocked| X[Refuse with reason]

&#x20;   C -->|safe| D[DuckDB read-only]

&#x20;   D -->|error| B

&#x20;   D --> E[Chart + table + summary + SQL]

```



## What makes it different from a basic text-to-SQL demo

- **Business context, not just a schema.** A glossary tells the LLM that revenue excludes canceled orders and that customers are counted by `customer_unique_id`, where a basic demo sends the question straight to the model.
- **Safe by design.** Only a single read-only SELECT runs, file-reading functions are blocked and rows are capped, where a basic demo runs whatever SQL comes back.
- **Self-correcting.** A failed query is retried once using the database error message, where a basic demo just fails.
- **Measured accuracy.** A 31-question evaluation set with expected SQL (see below), where a basic demo has no accuracy measurement.
- **Verifiable answers.** It auto-picks a chart, writes a short summary and always shows the SQL, where a basic demo shows only a table.


## Business insights from the data



These came from questions asked in the app:



- **Late delivery hurts reviews.** Among delivered orders, on-time deliveries average 4.29 stars (88,030 reviews) while late deliveries average 2.57 stars (7,674 reviews). This is an association, not proof of cause, but it points to delivery reliability as a lever for customer satisfaction.

- **Revenue is concentrated in a few categories.** The top three are health_beauty (R$1.26M), watches_gifts (R$1.20M) and bed_bath_table (R$1.04M), followed by sports_leisure and computers_accessories.

- **Retention is very low.** Only about 3.1% of customers placed more than one order, so growth depends almost entirely on acquiring new customers.

- **Revenue grew roughly eightfold during 2017.** Monthly revenue rose from about R$120k in January 2017 to around R$1.0M by November 2017, then stayed near that level through mid-2018. The first and last few months of the dataset are incomplete, so I excluded them from trend conclusions.



## Evaluation



I wrote 31 test questions with hand-written correct SQL (29 data questions and 2 that must be refused: one with no matching data and one destructive request). The runner compares result sets, not SQL text.



- **First run: 29/31 (93.5%).** Both failures came from the model applying the "exclude canceled orders" rule where the question did not call for it.

- **After one glossary fix: 31/31.** I added a rule about when the status filter applies and defined "products sold".



Full history is in [`eval/HISTORY.md`](eval/HISTORY.md), and the latest run is in [`eval/results.md`](eval/results.md).



**Limitations:** the test set was written by the same person who wrote the glossary, and I adjusted one expected answer after seeing the failures. The score shows the assistant follows the documented definitions, not that it is 100% accurate on unseen questions. A holdout set written without looking at the glossary is the fair next test.



## Tech stack



Python, Streamlit, DuckDB, Pandas, Plotly, Google Gemini API.



## Run it locally



```

git clone https://github.com/Pragyan43/text-to-sql-assistant.git

cd text-to-sql-assistant

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt

```



Create a `.env` file with:

```

GEMINI_API_KEY=your_key_here

GEMINI_MODEL=gemini-3.5-flash-lite

```

Then:

```

streamlit run app.py

python eval/run_eval.py

```

The app builds its DuckDB database from the Parquet files in `data/parquet/` on first start.



## Project structure



```

app.py                 Streamlit interface

src/llm.py             SQL generation and result summaries

src/sql_guard.py       Query safety checks

src/pipeline.py        Question -> SQL -> run -> retry

src/charts.py          Automatic chart selection

src/schema.md          Schema and business glossary given to the LLM

src/load_data.py       Builds the DuckDB database

eval/                  Test questions, runner, results and history

data/parquet/          Compressed data files

```



## Known limitations



- Accuracy depends on the glossary: new business terms need to be defined in `schema.md`.

- The app uses a free-tier LLM API, so it can be slow or rate-limited at busy times, and each session is capped at 25 questions.

- The dataset covers 2016-2018 and is sparse at both ends, so year comparisons need care.



## Data credit



Data: Brazilian E-Commerce Public Dataset by Olist, from Kaggle. Check the dataset page for its license terms.

