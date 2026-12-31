
from dataclasses import dataclass
from typing import Optional


INDIA_CODE_URL = "https://www.indiacode.gov.in/"
E_GAZETTE_URL = "https://egazette.gov.in/"


@dataclass(frozen=True)
class LegalSource:
    source_id: str
    title: str
    short_title: str
    act_number: str
    year: int
    issuing_body: str
    jurisdiction: str
    source_authority: str
    source_portal_url: str
    document_url: Optional[str]
    publication_date: Optional[str]
    effective_from: Optional[str]
    commencement_status: str
    verification_status: str
    priority: int
    topics: tuple[str, ...]


LEGAL_SOURCES: tuple[LegalSource, ...] = (
    LegalSource(
        source_id="IN_ACT_1872_09",
        title="The Indian Contract Act, 1872",
        short_title="Indian Contract Act",
        act_number="9 of 1872",
        year=1872,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=1,
        topics=(
            "contract formation",
            "contractual obligations",
            "breach of contract",
            "damages",
            "indemnity",
            "guarantee",
            "discharge of contract",
            "contingent contracts",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_1963_47",
        title="The Specific Relief Act, 1963",
        short_title="Specific Relief Act",
        act_number="47 of 1963",
        year=1963,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=2,
        topics=(
            "specific performance",
            "contractual remedies",
            "injunctions",
            "rescission",
            "cancellation of instruments",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_1996_26",
        title="The Arbitration and Conciliation Act, 1996",
        short_title="Arbitration and Conciliation Act",
        act_number="26 of 1996",
        year=1996,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=1,
        topics=(
            "arbitration",
            "dispute resolution",
            "arbitration agreements",
            "arbitral awards",
            "jurisdiction",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_1957_14",
        title="The Copyright Act, 1957",
        short_title="Copyright Act",
        act_number="14 of 1957",
        year=1957,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=1,
        topics=(
            "copyright",
            "intellectual property",
            "ownership",
            "assignment",
            "licensing",
            "software",
            "work products",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_1970_39",
        title="The Patents Act, 1970",
        short_title="Patents Act",
        act_number="39 of 1970",
        year=1970,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=2,
        topics=(
            "patents",
            "intellectual property",
            "patent ownership",
            "assignment",
            "licensing",
            "inventions",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_1999_47",
        title="The Trade Marks Act, 1999",
        short_title="Trade Marks Act",
        act_number="47 of 1999",
        year=1999,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=2,
        topics=(
            "trademarks",
            "intellectual property",
            "brand ownership",
            "licensing",
            "assignment",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_2000_21",
        title="The Information Technology Act, 2000",
        short_title="Information Technology Act",
        act_number="21 of 2000",
        year=2000,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=2,
        topics=(
            "electronic records",
            "electronic signatures",
            "digital contracts",
            "cybersecurity",
            "data protection",
        ),
    ),
    LegalSource(
        source_id="IN_ACT_2023_22",
        title="The Digital Personal Data Protection Act, 2023",
        short_title="Digital Personal Data Protection Act",
        act_number="22 of 2023",
        year=2023,
        issuing_body="Parliament of India",
        jurisdiction="India",
        source_authority="India Code",
        source_portal_url=INDIA_CODE_URL,
        document_url=None,
        publication_date=None,
        effective_from=None,
        commencement_status="verify",
        verification_status="pending",
        priority=1,
        topics=(
            "personal data",
            "data processing",
            "data protection",
            "data fiduciary",
            "data processor",
            "privacy obligations",
        ),
    ),
)


def get_source(source_id: str) -> Optional[LegalSource]:
    return next(
        (source for source in LEGAL_SOURCES if source.source_id == source_id),
        None,
    )


def get_sources_by_topic(topic: str) -> tuple[LegalSource, ...]:
    normalized_topic = topic.strip().lower()

    return tuple(
        source
        for source in LEGAL_SOURCES
        if any(
            normalized_topic in registered_topic.lower()
            for registered_topic in source.topics
        )
    )


def get_sources_by_priority(
    priority: int,
) -> tuple[LegalSource, ...]:
    return tuple(
        source
        for source in LEGAL_SOURCES
        if source.priority == priority
    )


def get_all_sources() -> tuple[LegalSource, ...]:
    return LEGAL_SOURCES
