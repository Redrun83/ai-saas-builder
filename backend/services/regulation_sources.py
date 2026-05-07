class RegulationSourceConnector:
    """
    Stub for future official EU regulation source connectors (EUR-Lex, CELLAR, data.europa.eu).
    For MVP, only local seed file is used.
    """
    def fetch_regulation(self, celex_id: str):
        # In future: fetch from EUR-Lex or other official sources
        raise NotImplementedError("Official source fetching not implemented in MVP.")
