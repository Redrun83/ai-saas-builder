from models import Regulation, RegulationVersion, LegalArticle, Obligation, Control, ControlMapping, EvidenceRequirement
from sqlalchemy.orm import Session
import datetime

def ingest_regulation_from_seed(db: Session, parsed):
    # Regulation
    reg = parsed['regulation']
    regulation = db.query(Regulation).filter_by(celex_id=reg.get('celex_id')).first()
    if not regulation:
        regulation = Regulation(
            celex_id=reg.get('celex_id'),
            title=reg.get('title'),
            description=reg.get('description'),
            source_url=reg.get('source_url'),
            effective_date=reg.get('effective_date'),
            last_checked=datetime.datetime.utcnow()
        )
        db.add(regulation)
        db.commit()
        db.refresh(regulation)

    # Articles
    article_objs = []
    for art in parsed['articles']:
        article = db.query(LegalArticle).filter_by(regulation_id=regulation.id, article_number=art['article_number']).first()
        if not article:
            article = LegalArticle(
                regulation_id=regulation.id,
                article_number=art['article_number'],
                title=art.get('title'),
                text=art.get('text')
            )
            db.add(article)
            db.commit()
            db.refresh(article)
        article_objs.append(article)

    # Obligations
    obligation_objs = []
    for idx, obl in enumerate(parsed['obligations']):
        # Find article
        article = next((a for a in article_objs if a.article_number == obl['article_number']), None)
        if not article:
            continue
        obligation = db.query(Obligation).filter_by(article_id=article.id, text=obl['text']).first()
        if not obligation:
            obligation = Obligation(
                article_id=article.id,
                text=obl['text'],
                normalized_text=obl.get('normalized_text')
            )
            db.add(obligation)
            db.commit()
            db.refresh(obligation)
        obligation_objs.append(obligation)

    # Controls
    control_objs = []
    for ctrl in parsed['controls']:
        control = db.query(Control).filter_by(name=ctrl['name']).first()
        if not control:
            control = Control(
                name=ctrl['name'],
                description=ctrl.get('description'),
                status="pending"
            )
            db.add(control)
            db.commit()
            db.refresh(control)
        control_objs.append(control)

    # Control Mappings
    mapping_objs = []
    for idx, mapping in enumerate(parsed['control_mappings']):
        obligation = obligation_objs[mapping['obligation_index']]
        control = control_objs[mapping['control_index']]
        cm = db.query(ControlMapping).filter_by(obligation_id=obligation.id, control_id=control.id).first()
        if not cm:
            cm = ControlMapping(
                obligation_id=obligation.id,
                control_id=control.id,
                mapping_confidence=mapping.get('mapping_confidence', 100),
                mapping_method=mapping.get('mapping_method', 'manual')
            )
            db.add(cm)
            db.commit()
            db.refresh(cm)
        mapping_objs.append(cm)

    # Evidence Requirements
    for er in parsed['evidence_requirements']:
        cm = mapping_objs[er['control_mapping_index']]
        exists = db.query(EvidenceRequirement).filter_by(control_mapping_id=cm.id, requirement_type=er['requirement_type'], description=er['description']).first()
        if not exists:
            req = EvidenceRequirement(
                control_mapping_id=cm.id,
                requirement_type=er['requirement_type'],
                description=er.get('description'),
                weight=er.get('weight', 0)
            )
            db.add(req)
            db.commit()
