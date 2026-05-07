import json
from typing import Dict, Any, List

class RegulationParser:
    """
    Parses regulation seed file into articles, obligations, and controls.
    """
    def __init__(self, seed_data: Dict[str, Any]):
        self.seed_data = seed_data

    def get_regulation(self) -> Dict[str, Any]:
        return self.seed_data.get("regulation", {})

    def get_articles(self) -> List[Dict[str, Any]]:
        return self.seed_data.get("articles", [])

    def get_obligations(self) -> List[Dict[str, Any]]:
        return self.seed_data.get("obligations", [])

    def get_controls(self) -> List[Dict[str, Any]]:
        return self.seed_data.get("controls", [])
