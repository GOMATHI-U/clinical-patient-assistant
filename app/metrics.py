import re
import textstat

def lix_score(text: str) -> float:
    words = re.findall(r"\b[\w'-]+\b", text)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not words or not sentences:
        return 0.0
    long_words = sum(1 for w in words if len(w) > 6)
    return round((len(words) / len(sentences)) + (100 * long_words / len(words)), 2)

def readability(text: str) -> dict:
    return {
        "Flesch Reading Ease": round(textstat.flesch_reading_ease(text), 2) if text.strip() else 0.0,
        "LIX": lix_score(text),
    }

def extraction_scores(predicted: set[str], reference: set[str]) -> dict:
    tp = len(predicted & reference)
    fp = len(predicted - reference)
    fn = len(reference - predicted)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}
