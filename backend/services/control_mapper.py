from typing import List, Dict, Any

class ControlMapper:
    """
    Maps obligations to controls and defines evidence requirements.
    """
    def __init__(self, controls: List[Dict[str, Any]], obligations: List[Dict[str, Any]]):
        self.controls = controls
        self.obligations = obligations

    def map_controls_to_obligations(self) -> List[Dict[str, Any]]:
        """
        Returns a list of mappings: {control, obligation, evidence_requirements}
        """
        mappings = []
        for control in self.controls:
            # Find obligation by text match
            obligation = next((o for o in self.obligations if o["text"] == control["obligation_text"]), None)
            if obligation:
                mappings.append({
                    "control": control,
                    "obligation": obligation,
                    "evidence_requirements": control.get("evidence_requirements", [])
                })
        return mappings
