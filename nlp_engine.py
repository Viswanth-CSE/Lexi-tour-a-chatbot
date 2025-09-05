import spacy
from typing import Tuple, List


nlp = spacy.load("en_core_web_sm")

def preprocess(text: str) -> str:
    """
    Basic clean + lemmatize for intent rules.
    """
    doc = nlp(text)
    tokens = [token.lemma_.lower() for token in doc if token.is_alpha and not token.is_stop]
    return " ".join(tokens)

def extract_entities(text: str) -> List[Tuple[str, str]]:
    """
    Return list of (entity_text, label) from spaCy
    Useful for extracting GPE (cities/locations), ORG, etc.
    """
    doc = nlp(text)
    return [(ent.text, ent.label_) for ent in doc.ents]
