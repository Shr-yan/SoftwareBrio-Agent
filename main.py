import asyncio
import os
from typing import List

from dotenv import load_dotenv

from src.crawler import crawl_domain
from src.exporter import save_outputs
from src.extractor import extract_enrichment

DEFAULT_DOMAINS = ["postman.com", "supabase.com", "vapi.ai"]


async def run_pipeline(domains: List[str]) -> None:
    load_dotenv()
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    max_subpages = int(os.getenv("MAX_SUBPAGES", "4"))
    enable_ddg = os.getenv("ENABLE_DDG_FALLBACK", "true").lower() == "true"

    results = []
    for domain in domains:
        print(f"[INFO] Crawling {domain}...")
        crawled = await crawl_domain(domain, max_subpages=max_subpages)
        print(f"[INFO] Extracting structured lead data for {domain}...")
        enriched = extract_enrichment(crawled, model=model, enable_ddg_fallback=enable_ddg)
        results.append(enriched)
        print(
            f"[DONE] {domain} | confidence={enriched.data_confidence_score:.2f} | "
            f"tokens={enriched.prompt_tokens + enriched.completion_tokens}"
        )

    save_outputs(results, out_dir="output")
    print("[SUCCESS] Saved output/output.json and output/output.csv")


if __name__ == "__main__":
    asyncio.run(run_pipeline(DEFAULT_DOMAINS))