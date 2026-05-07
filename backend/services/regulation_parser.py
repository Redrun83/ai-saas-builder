def parse_regulation(seed_data):
    regulation = seed_data.get('regulation', {})
    articles = seed_data.get('articles', [])
    obligations = seed_data.get('obligations', [])
    controls = seed_data.get('controls', [])
    control_mappings = seed_data.get('control_mappings', [])
    evidence_requirements = seed_data.get('evidence_requirements', [])
    return {
        'regulation': regulation,
        'articles': articles,
        'obligations': obligations,
        'controls': controls,
        'control_mappings': control_mappings,
        'evidence_requirements': evidence_requirements
    }
