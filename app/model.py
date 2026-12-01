import csv
import os
import tempfile
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from app.config import MODEL_PATH

DATA_PATH = Path(__file__).resolve().parent.parent / 'data' / 'tickets.csv'


def train(path=MODEL_PATH):
    with DATA_PATH.open(encoding='utf-8', newline='') as source:
        rows = list(csv.DictReader(source))
    texts = [row['text'].strip() for row in rows]
    if not texts or any(not text for text in texts):
        raise ValueError('Training data is empty')
    models = {}
    for label in ('category', 'priority'):
        model = make_pipeline(
            TfidfVectorizer(analyzer='char', ngram_range=(2, 5), min_df=1),
            LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42),
        )
        model.fit(texts, [row[label].strip() for row in rows])
        models[label] = model
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix='.joblib', delete=False) as tmp:
        temp_path = tmp.name
    try:
        joblib.dump(models, temp_path)
        os.replace(temp_path, target)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    return {'samples': len(rows), 'categories': sorted(set(row['category'].strip() for row in rows))}


class Predictor:
    def __init__(self, path=MODEL_PATH):
        self.path = Path(path)
        self.models = None
        self.modified_ns = None

    def predict(self, text):
        if not self.path.exists():
            train(self.path)
        modified_ns = self.path.stat().st_mtime_ns
        if self.models is None or modified_ns != self.modified_ns:
            self.models = joblib.load(self.path)
            self.modified_ns = modified_ns
        result = {}
        probabilities = []
        for label, model in self.models.items():
            scores = model.predict_proba([text])[0]
            best = scores.argmax()
            result[label] = str(model.classes_[best])
            probabilities.append(float(scores[best]))
        result['confidence'] = round(min(probabilities), 4)
        return result
