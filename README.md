# Autonomous Lead Enrichment Agent

A Python-based lead enrichment pipeline built for the **SoftwareBrio AI Engineer Intern** practical assignment. It takes target company domains, crawls dynamic web pages with Playwright, strips boilerplate HTML to keep LLM prompts compact, extracts structured B2B intelligence with Pydantic and Groq, and exports both JSON and CSV outputs.

## Architecture & Pipeline

1. **Crawling (`src/crawler.py`)**: Launches headless Chromium via Playwright, normalizes domains, fetches the homepage, discovers relevant subpages (`/about`, `/team`, `/company`, `/contact`, `/pricing`, `/careers`), and handles timeouts or HTTP errors without aborting the batch.
2. **Preprocessing & Token Optimization (`src/crawler.py`)**: Removes `<script>`, `<style>`, `<svg>`, `<noscript>`, `<iframe>`, and navigation/footer noise, deduplicates lines, extracts regex-matched public emails, and caps text chunks before LLM calls.
3. **Structured Extraction (`src/extractor.py`)**: Uses Pydantic models (`CompanyEnrichment`, `TeamMember`) and Groq JSON-mode extraction with model fallbacks (`openai/gpt-oss-120b` default), optional DuckDuckGo `linkedin.com/in` lookup, and per-domain token/cost tracking.
4. **Export (`src/exporter.py`)**: Writes `output/output.json` and `output/output.csv`.

## Project Structure

```text
lead-enrichment-agent/
├── main.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── schemas.py
│   ├── crawler.py
│   ├── extractor.py
│   └── exporter.py
└── output/
    ├── output.json
    └── output.csv