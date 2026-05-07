from database import SessionLocal, init_db
from models import Regulation, RegulationVersion, LegalArticle, Obligation, AuditLog


EU_REGULATIONS = [
    {
        "code": "NIS2",
        "title": "Directive (EU) 2022/2555",
        "description": "Directive on measures for a high common level of cybersecurity across the Union.",
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022L2555",
        "celex_id": "32022L2555",
        "effective_date": "2023-01-16",
        "articles": [
            {
                "article_number": "Article 21",
                "title": "Cybersecurity risk-management measures",
                "text": "Member States shall ensure that essential and important entities take appropriate and proportionate technical, operational and organisational measures to manage the risks posed to the security of network and information systems.",
                "obligations": [
                    "Implement appropriate and proportionate cybersecurity risk-management measures.",
                    "Address incident handling.",
                    "Address business continuity including backup management and disaster recovery.",
                    "Address supply chain security.",
                    "Address security in network and information systems acquisition, development and maintenance.",
                    "Address policies and procedures to assess effectiveness of cybersecurity risk-management measures.",
                    "Address basic cyber hygiene practices and cybersecurity training.",
                    "Address policies and procedures regarding cryptography and encryption.",
                    "Address human resources security, access control policies and asset management.",
                    "Use multi-factor authentication or continuous authentication where appropriate.",
                ],
            },
            {
                "article_number": "Article 23",
                "title": "Reporting obligations",
                "text": "Essential and important entities shall notify significant incidents to their CSIRT or competent authority in accordance with the Directive.",
                "obligations": [
                    "Notify significant incidents to the relevant CSIRT or competent authority.",
                    "Provide early warning where applicable.",
                    "Provide incident notification and final report according to required timelines.",
                ],
            },
        ],
    },
    {
        "code": "GDPR",
        "title": "Regulation (EU) 2016/679",
        "description": "General Data Protection Regulation on the protection of natural persons with regard to the processing of personal data.",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2016/679/oj",
        "celex_id": "32016R0679",
        "effective_date": "2016-05-24",
        "articles": [
            {
                "article_number": "Article 32",
                "title": "Security of processing",
                "text": "The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk.",
                "obligations": [
                    "Implement appropriate technical and organisational security measures.",
                    "Consider pseudonymisation and encryption of personal data.",
                    "Ensure confidentiality, integrity, availability and resilience of processing systems.",
                    "Maintain ability to restore availability and access to personal data.",
                    "Regularly test, assess and evaluate effectiveness of security measures.",
                ],
            }
        ],
    },
    {
        "code": "AI_ACT",
        "title": "Regulation (EU) 2024/1689",
        "description": "EU Artificial Intelligence Act laying down harmonised rules on artificial intelligence.",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj",
        "celex_id": "32024R1689",
        "effective_date": "2024-08-01",
        "articles": [
            {
                "article_number": "Article 9",
                "title": "Risk management system",
                "text": "A risk management system shall be established, implemented, documented and maintained in relation to high-risk AI systems.",
                "obligations": [
                    "Establish and maintain a risk management system for high-risk AI systems.",
                    "Identify and analyse known and reasonably foreseeable risks.",
                    "Adopt suitable risk management measures.",
                    "Document the risk management process.",
                ],
            }
        ],
    },
    {
        "code": "DORA",
        "title": "Regulation (EU) 2022/2554",
        "description": "Digital Operational Resilience Act for the financial sector.",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2022/2554/oj",
        "celex_id": "32022R2554",
        "effective_date": "2023-01-16",
        "articles": [
            {
                "article_number": "Article 5",
                "title": "Governance and organisation",
                "text": "Financial entities shall have an internal governance and control framework that ensures effective and prudent management of ICT risk.",
                "obligations": [
                    "Maintain governance and control framework for ICT risk.",
                    "Ensure management body responsibility for digital operational resilience.",
                    "Define roles and responsibilities for ICT risk management.",
                ],
            }
        ],
    },
    {
        "code": "CSRD",
        "title": "Directive (EU) 2022/2464",
        "description": "Corporate Sustainability Reporting Directive.",
        "source_url": "https://eur-lex.europa.eu/eli/dir/2022/2464/oj",
        "celex_id": "32022L2464",
        "effective_date": "2023-01-05",
        "articles": [
            {
                "article_number": "Article 1",
                "title": "Amendments to sustainability reporting requirements",
                "text": "Directive introducing sustainability reporting requirements for certain undertakings.",
                "obligations": [
                    "Report sustainability information according to applicable EU sustainability reporting standards.",
                    "Include information necessary to understand undertaking impacts, risks and opportunities.",
                ],
            }
        ],
    },
]


def get_or_create_regulation(db, item):
    regulation = db.query(Regulation).filter(Regulation.code == item["code"]).first()

    if not regulation:
        regulation = Regulation(
            code=item["code"],
            title=item["title"],
            description=item["description"],
            source_url=item["source_url"],
        )
        db.add(regulation)
        db.flush()
    else:
        regulation.title = item["title"]
        regulation.description = item["description"]
        regulation.source_url = item["source_url"]

    return regulation


def seed():
    init_db()
    db = SessionLocal()

    for item in EU_REGULATIONS:
        regulation = get_or_create_regulation(db, item)

        version = (
            db.query(RegulationVersion)
            .filter(RegulationVersion.regulation_id == regulation.id)
            .filter(RegulationVersion.celex_id == item["celex_id"])
            .first()
        )

        if not version:
            db.add(
                RegulationVersion(
                    regulation_id=regulation.id,
                    version="official_seed",
                    celex_id=item["celex_id"],
                    source_url=item["source_url"],
                    effective_date=item["effective_date"],
                )
            )

        for article_item in item["articles"]:
            article = (
                db.query(LegalArticle)
                .filter(LegalArticle.regulation_id == regulation.id)
                .filter(LegalArticle.article_number == article_item["article_number"])
                .first()
            )

            if not article:
                article = LegalArticle(
                    regulation_id=regulation.id,
                    article_number=article_item["article_number"],
                    title=article_item["title"],
                    text=article_item["text"],
                )
                db.add(article)
                db.flush()
            else:
                article.title = article_item["title"]
                article.text = article_item["text"]

            for obligation_text in article_item["obligations"]:
                existing = (
                    db.query(Obligation)
                    .filter(Obligation.article_id == article.id)
                    .filter(Obligation.obligation_text == obligation_text)
                    .first()
                )

                if not existing:
                    db.add(
                        Obligation(
                            article_id=article.id,
                            obligation_text=obligation_text,
                            obligation_type="regulatory",
                            target_entity="regulated_entity",
                            severity="medium",
                        )
                    )

    db.add(
        AuditLog(
            actor="seed_eu_regulations",
            action="seed_official_eu_regulation_records",
            details="Seeded official EU regulation metadata, selected articles, and structured obligations.",
        )
    )

    db.commit()
    db.close()
    print("Seeded official EU regulation records")


if __name__ == "__main__":
    seed()
