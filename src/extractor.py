import json
import os
import re
from typing import List, Optional
from urllib.parse import quote_plus

import httpx
from groq import Groq

from src.schemas import CompanyEnrichment, TeamMember


def lookup_linkedin_duckduckgo(company: str, person_name: str) -> Optional[str]:
    query = quote_plus(f'site:linkedin.com/in "{person_name}" "{company}"')
    url = f"https://html.duckduckgo.com/html/?q={query}"
    try:
        resp = httpx.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8.0)
        match = re.search(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", resp.text)
        return match.group(0) if match else None
    except Exception:
        return None


def extract_enrichment(
    crawl_data: dict,
    model: str = "llama-3.3-70b-versatile",
    enable_ddg_fallback: bool = True,
) -> CompanyEnrichment:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    domain = crawl_data["domain"]
    errors: List[str] = list(crawl_data.get("errors", []))

    if not api_key:
        errors.append("Missing GROQ_API_KEY; returned fallback record.")
        return CompanyEnrichment(
            domain=domain,
            company_overview="Extraction skipped because GROQ_API_KEY is not configured.",
            target_audience_icp="Unknown",
            contact_emails=crawl_data.get("emails", []),
            data_confidence_score=0.1,
            pages_crawled=crawl_data.get("pages_crawled", []),
            errors=errors,
        )

    client = Groq(api_key=api_key)
    schema = CompanyEnrichment.model_json_schema()

    prompt = (
        f"Domain: {domain}\n"
        f"Regex-detected emails: {crawl_data.get('emails', [])}\n"
        f"Crawled content:\n{crawl_data.get('content', '')}\n\n"
        "Extract company_overview (strictly 2 sentences), target_audience_icp, "
        "contact_emails, key_leadership (name, role, linkedin_url if present), "
        "and data_confidence_score (0.0 to 1.0). Do not invent facts."
    )

    prompt_tokens = 0
    completion_tokens = 0
    raw_content = "{}"

    try:
        completion = client.chat.completions.create(
            model=model,
            temperature=0.1,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise B2B lead enrichment analyst. "
                        "Return ONLY valid JSON matching this schema:\n"
                        f"{json.dumps(schema)}"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        raw_content = completion.choices[0].message.content or "{}"
        if completion.usage:
            prompt_tokens = completion.usage.prompt_tokens or 0
            completion_tokens = completion.usage.completion_tokens or 0
    except Exception as exc:
        errors.append(f"Groq API error: {type(exc).__name__}: {exc}")

    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError:
        errors.append("Failed to parse LLM JSON; used minimal fallback.")
        parsed = {}

    merged_emails = sorted(
        set(crawl_data.get("emails", []) + (parsed.get("contact_emails") or []))
    )

    leadership: List[TeamMember] = []
    company_brand = domain.split(".")[0]
    for member in parsed.get("key_leadership") or []:
        name = (member.get("name") or "").strip()
        role = (member.get("role") or "").strip()
        if not name:
            continue
        linkedin = member.get("linkedin_url")
        if not linkedin and enable_ddg_fallback:
            linkedin = lookup_linkedin_duckduckgo(company_brand, name)
        leadership.append(TeamMember(name=name, role=role or "Leadership", linkedin_url=linkedin))

    
    estimated_cost = round((prompt_tokens * 0.59 + completion_tokens * 0.79) / 1_000_000, 6)

    return CompanyEnrichment(
        domain=domain,
        company_overview=(parsed.get("company_overview") or "Overview unavailable.").strip(),
        target_audience_icp=(parsed.get("target_audience_icp") or "Not specified.").strip(),
        contact_emails=merged_emails,
        key_leadership=leadership,
        data_confidence_score=float(parsed.get("data_confidence_score") or 0.4),
        pages_crawled=crawl_data.get("pages_crawled", []),
        errors=errors,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=estimated_cost,
    )