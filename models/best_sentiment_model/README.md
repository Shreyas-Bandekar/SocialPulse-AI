# Best Sentiment Analysis Model - SocialPulse AI

This directory contains the production sentiment classifier configuration for SocialPulse AI.

### Model Specifications:
- **Model Architecture**: LinearSVC (Tuned Word+Char)
- **Evaluation Class Metric (Macro F1)**: 0.7088
- **Test Accuracy**: 0.7061

### Label Mapping:
- negative
- neutral
- positive

### Deployment Usage Pattern:
```python
import joblib
model = joblib.load('sentiment_model.joblib')
vectorizer = joblib.load('tfidf_vectorizer.joblib')

predictions = model.predict(vectorizer.transform(["SocialPulse is amazing!"]))
print(predictions) 
```
