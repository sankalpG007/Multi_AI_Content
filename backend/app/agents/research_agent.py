"""Research agent combining grounded Tavily web search with Gemini synthesis."""

from dataclasses import dataclass
import json
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema
from app.schemas.research import SourceReference
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService


class _GeminiResearchSynthesis(BaseModel):
    """Structured schema expected from Gemini synthesis."""

    research_summary: str = Field(..., min_length=10)
    key_findings: List[str] = Field(..., min_length=1)
    potential_content_angles: List[str] = Field(..., min_length=1)
    relevant_keywords: List[str] = Field(..., min_length=1)
    cited_source_urls: List[str] = Field(default_factory=list)
    claims_requiring_company_verification: List[str] = Field(default_factory=list)
    research_limitations: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class ResearchDraft:
    """Validated research output ready for database persistence."""

    search_query: str
    research_summary: str
    key_findings: List[str]
    potential_content_angles: List[str]
    relevant_keywords: List[str]
    source_references: List[SourceReference]
    claims_requiring_company_verification: List[str]
    research_limitations: List[str]


class ResearchAgent:
    """Grounded research agent that never fabricates citations or company claims."""

    def __init__(
        self,
        tavily_service: TavilyService,
        gemini_service: GeminiService,
    ) -> None:
        self._tavily = tavily_service
        self._gemini = gemini_service

    def build_search_query(
        self,
        *,
        business: BusinessProfileSchema,
        topic: str,
        language: str,
    ) -> str:
        """Build a focused web search query aligned to the business domain and market."""
        clean_topic = " ".join(topic.split())
        if business.business_id == "real_estate":
            return f"{clean_topic} India real estate property market guide"
        if business.business_id == "numerology":
            return f"{clean_topic} numerology traditional meanings insights"
        return f"{clean_topic} {business.target_market} {language}"

    def run(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        topic: str,
        language: str,
        objective: Optional[str] = None,
    ) -> ResearchDraft:
        """Execute Tavily web research and synthesize grounded findings with Gemini."""
        search_query = self.build_search_query(
            business=business,
            topic=topic,
            language=language,
        )
        sources = self._tavily.search(search_query)

        if not sources:
            return ResearchDraft(
                search_query=search_query,
                research_summary=(
                    f"No live web sources were returned by Tavily for '{topic}' in {language}. "
                    "No external claims were synthesized without verifiable sources."
                ),
                key_findings=[],
                potential_content_angles=[],
                relevant_keywords=[],
                source_references=[],
                claims_requiring_company_verification=[
                    "All company-specific claims require verified internal documents before publishing."
                ],
                research_limitations=[
                    "Tavily search returned zero results for this query.",
                    "Unverified model memory was intentionally not used as web research.",
                ],
            )

        system_instruction = self._build_system_instruction(business=business, language=language)
        prompt = self._build_prompt(
            business=business,
            channel=channel,
            topic=topic,
            language=language,
            objective=objective,
            search_query=search_query,
            sources=sources,
        )

        synthesis = self._gemini.generate_structured(
            prompt,
            response_model=_GeminiResearchSynthesis,
            system_instruction=system_instruction,
            temperature=0.2,
        )

        allowed_urls = {src.url for src in sources}
        cited_urls = {url for url in synthesis.cited_source_urls if url in allowed_urls}
        filtered_sources = (
            [src for src in sources if src.url in cited_urls] if cited_urls else sources
        )

        verification_claims = list(synthesis.claims_requiring_company_verification)
        limitations = list(synthesis.research_limitations)
        self._apply_domain_guardrails(
            business=business,
            verification_claims=verification_claims,
            limitations=limitations,
        )

        return ResearchDraft(
            search_query=search_query,
            research_summary=synthesis.research_summary.strip(),
            key_findings=[item.strip() for item in synthesis.key_findings if item.strip()],
            potential_content_angles=[
                item.strip() for item in synthesis.potential_content_angles if item.strip()
            ],
            relevant_keywords=[item.strip() for item in synthesis.relevant_keywords if item.strip()],
            source_references=filtered_sources,
            claims_requiring_company_verification=verification_claims,
            research_limitations=limitations,
        )

    @staticmethod
    def _build_system_instruction(*, business: BusinessProfileSchema, language: str) -> str:
        guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)
        domain_rules = (
            "Separate general India real estate market insights from any company-specific project claims."
            if business.business_id == "real_estate"
            else "Clearly label numerology and astrology concepts as traditional beliefs or interpretations, never as scientific facts or guaranteed outcomes."
        )
        lang_guidance = (
            "Write all narrative outputs in Hinglish (spoken Hindi written strictly in Roman/English alphabet, NOT Devanagari script)."
            if language == "Hinglish"
            else f"Write all narrative outputs (summary, findings, angles, verification notes, limitations) in {language}."
        )
        return (
            "You are a factual marketing research analyst. "
            "Synthesize ONLY from the provided Tavily web search snippets. "
            "Never invent statistics, prices, URLs, credentials, or company claims. "
            f"{lang_guidance}\n"
            f"Domain requirement: {domain_rules}\n"
            f"Mandatory business guardrails:\n{guardrails}"
        )

    @staticmethod
    def _build_prompt(
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        topic: str,
        language: str,
        objective: Optional[str],
        search_query: str,
        sources: List[SourceReference],
    ) -> str:
        serialized_sources = [
            {
                "title": src.title,
                "url": src.url,
                "snippet": src.snippet,
            }
            for src in sources
        ]
        payload = {
            "business_id": business.business_id,
            "company_name": business.company_name,
            "target_market": business.target_market,
            "verified_knowledge_status": business.verified_knowledge_status,
            "channel_id": channel.channel_id,
            "platform": channel.platform,
            "topic": topic,
            "objective": objective or "Not specified",
            "output_language": language,
            "search_query": search_query,
            "tavily_sources": serialized_sources,
        }
        return (
            "Analyze the following Tavily web sources and produce a structured JSON research report. "
            "In `cited_source_urls`, include ONLY exact URLs from `tavily_sources`.\n\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )

    @staticmethod
    def _apply_domain_guardrails(
        *,
        business: BusinessProfileSchema,
        verification_claims: List[str],
        limitations: List[str],
    ) -> None:
        if business.business_id == "real_estate":
            reminder = (
                "Company-specific project prices, RERA approvals, availability, amenities, ROI, "
                "and location advantages require verified documents from Real Game Changer by Dr. Amol Mourya."
            )
            if reminder not in verification_claims:
                verification_claims.append(reminder)
        elif business.business_id == "numerology":
            reminder = (
                "Consultation pricing, course schedules, product details, and practitioner credentials "
                "require confirmation from Megha Maurya - Numerology & Astro."
            )
            if reminder not in verification_claims:
                verification_claims.append(reminder)
            epistemic_note = (
                "Numerology and astrology interpretations reflect traditional belief systems "
                "rather than scientifically established facts and carry no guaranteed outcomes."
            )
            if epistemic_note not in limitations:
                limitations.append(epistemic_note)
