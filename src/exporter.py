import csv
import json
from pathlib import Path
from typing import List

from src.schemas import CompanyEnrichment


def save_outputs(records: List[CompanyEnrichment], out_dir: str = "output") -> None:
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    json_path = target / "output.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump([r.model_dump() for r in records], f, indent=2, ensure_ascii=False)

    csv_path = target / "output.csv"
    fieldnames = [
        "domain",
        "company_overview",
        "target_audience_icp",
        "contact_emails",
        "key_leadership",
        "data_confidence_score",
        "pages_crawled_count",
        "prompt_tokens",
        "completion_tokens",
        "estimated_cost_usd",
        "errors",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in records:
            writer.writerow(
                {
                    "domain": r.domain,
                    "company_overview": r.company_overview,
                    "target_audience_icp": r.target_audience_icp,
                    "contact_emails": "; ".join(r.contact_emails),
                    "key_leadership": "; ".join(
                        f"{m.name} ({m.role})" for m in r.key_leadership
                    ),
                    "data_confidence_score": r.data_confidence_score,
                    "pages_crawled_count": len(r.pages_crawled),
                    "prompt_tokens": r.prompt_tokens,
                    "completion_tokens": r.completion_tokens,
                    "estimated_cost_usd": r.estimated_cost_usd,
                    "errors": " | ".join(r.errors),
                }
            )