"""Telecom complaint classification with optional trained-model support."""
from pathlib import Path
import re
import joblib

MODEL_PATH = Path(__file__).resolve().parent / "models" / "telecom_classifier_augmented.pkl"
CONFIDENCE_THRESHOLD = 70.0

RULES = {
    "Network Connectivity": ["no signal", "no service", "network down", "cannot make calls", "call drop", "calls dropping", "no internet", "not connecting", "outage", "no connectivity", "broadband down", "los light", "sim not detected"],
    "Internet Speed": ["slow internet", "slow data", "slow speed", "buffering", "high latency", "speed is low", "poor speed", "slow broadband"],
    "Billing & Payments": ["bill", "billing", "charged", "payment", "recharge", "refund", "debit", "transaction", "roaming charge", "overcharged"],
    "SIM & Activation": ["sim activation", "sim not working", "sim replacement", "esim", "activation", "sim blocked", "no sim"],
    "Number Portability": ["porting", "port my number", "mnp", "port request"],
    "Plans & Add-ons": ["plan change", "data pack", "add-on", "addon", "data allowance", "plan upgrade", "plan downgrade"],
    "Account & Customer Care": ["login", "account", "customer care", "profile", "app not working", "password reset"],
    "Service Outage": ["area outage", "entire area", "multiple users", "maintenance", "widespread outage"]
}

class TelecomClassifier:
    def __init__(self, model_path=MODEL_PATH, confidence_threshold=CONFIDENCE_THRESHOLD):
        self.model_path = Path(model_path)
        self.confidence_threshold = float(confidence_threshold)
        self.model = joblib.load(self.model_path) if self.model_path.exists() else None

    def classify_complaint(self, complaint):
        if not isinstance(complaint, str) or not complaint.strip():
            return {"success": False, "error": "Please enter a valid telecom complaint."}
        text = re.sub(r"\\s+", " ", complaint.lower()).strip()
        if self.model is not None:
            try:
                probs = self.model.predict_proba([complaint])[0]
                model = self.model
                classes = model.classes_ if hasattr(model, "classes_") else list(model.named_steps.values())[-1].classes_
                idx = int(probs.argmax())
                category, confidence = str(classes[idx]), float(probs[idx] * 100)
            except Exception:
                category, confidence = self._rule_classify(text)
        else:
            category, confidence = self._rule_classify(text)
        review = confidence < self.confidence_threshold
        return {"success": True, "complaint": complaint.strip(), "category": category,
                "confidence": round(confidence, 2), "status": "Human Review Required" if review else "Automatically Classified",
                "requires_human_review": review}

    @staticmethod
    def _rule_classify(text):
        scores = {category: sum(1 for phrase in phrases if phrase in text) for category, phrases in RULES.items()}
        best = max(scores, key=scores.get)
        hits = scores[best]
        if hits == 0:
            return "Other / Human Review", 45.0
        return best, min(92.0, 66.0 + hits * 9.0)

_default_classifier = None
def get_classifier():
    global _default_classifier
    if _default_classifier is None:
        _default_classifier = TelecomClassifier()
    return _default_classifier
def classify_complaint(complaint):
    return get_classifier().classify_complaint(complaint)
