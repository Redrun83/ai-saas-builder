import os
import sys
import json
import datetime
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from sqlalchemy.orm import Session
from database import SessionLocal, init_db
from models import (
    Regulation, RegulationVersion, LegalArticle, Obligation, Control, ControlMapping, EvidenceRequirement
)
from services.regulation_parser import RegulationParser
from services.control_mapper import ControlMapper

SEED_PATH = os.path.join(os.path.dirname(__file__), '../data/nis2_controls_seed.json')

def main():
    init_db()
    db: Session = SessionLocal()
    with open(SEED_PATH, 'r') as f:
        seed = json.load(f)
    parser = RegulationParser(seed)
    reg_data = parser.get_regulation()
    articles = parser.get_articles()
    obligations = parser.get_obligations()
    controls = parser.get_controls()

    # Upsert Regulation
    reg = db.query(Regulation).filter_by(celex_id=reg_data.get('celex_id')).first()
    if not reg:
        reg = Regulation(
            celex_id=reg_data.get('celex_id'),
            title=reg_data.get('title'),
            description=reg_data.get('description'),
            source_url=reg_data.get('source_url'),
            effective_date=reg_data.get('effective_date'),
            last_checked=datetime.datetime.utcnow()
        )
        db.add(reg)
        db.commit()
        db.refresh(reg)

    # Upsert Articles
    article_objs = {}
    for art in articles:
        article = db.query(LegalArticle).filter_by(regulation_id=reg.id, article_number=art['article_number']).first()
        if not article:
            article = LegalArticle(
                regulation_id=reg.id,
                article_number=art['article_number'],
                title=art.get('title'),
                text=art.get('text')
            )
            db.add(article)
            db.commit()
            db.refresh(article)
        article_objs[art['article_number']] = article

    # Upsert Obligations
    obligation_objs = {}
    for obl in obligations:
        article = article_objs.get(obl['article_number'])
        if not article:
            continue
        obligation = db.query(Obligation).filter_by(article_id=article.id, text=obl['text']).first()
        if not obligation:
            obligation = Obligation(
                article_id=article.id,
                text=obl['text'],
                normalized_text=obl['text']
            )
            db.add(obligation)
            db.commit()
            db.refresh(obligation)
        obligation_objs[obl['text']] = obligation

    # Upsert Controls and Mappings
    mapper = ControlMapper(controls, obligations)
    mappings = mapper.map_controls_to_obligations()
    for mapping in mappings:
        control = db.query(Control).filter_by(name=mapping['control']['name']).first()
        if not control:
            control = Control(
                name=mapping['control']['name'],
                description=mapping['control'].get('description'),
                status='pending',
                organization_id=None
            )
            db.add(control)
            db.commit()
            db.refresh(control)
        obligation = obligation_objs.get(mapping['obligation']['text'])
        if not obligation:
            continue
        # Upsert ControlMapping
        cm = db.query(ControlMapping).filter_by(obligation_id=obligation.id, control_id=control.id).first()
        if not cm:
            cm = ControlMapping(
                obligation_id=obligation.id,
                control_id=control.id,
                mapping_confidence=100,
                mapping_method='manual'
            )
            db.add(cm)
            db.commit()
            db.refresh(cm)
        # Upsert EvidenceRequirements
        for er in mapping['evidence_requirements']:
            er_obj = db.query(EvidenceRequirement).filter_by(control_mapping_id=cm.id, requirement_type=er['type']).first()
            if not er_obj:
                er_obj = EvidenceRequirement(
                    control_mapping_id=cm.id,
                    requirement_type=er['type'],
                    description=er.get('description'),
                    weight=er.get('weight')
                )
                db.add(er_obj)
                db.commit()
    db.close()
    print('NIS2 seed ingestion complete.')

if __name__ == '__main__':
    main()
