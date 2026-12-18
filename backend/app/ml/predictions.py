import os
import joblib
import pandas as pd
import logging

from app.ml.training_pipeline import MODEL_DIR

logger = logging.getLogger(__name__)

def load_model(filename):
    filepath = os.path.join(MODEL_DIR, filename)
    if os.path.exists(filepath):
        return joblib.load(filepath)
    return None

def predict_priority(task_data: dict) -> str:
    """Predicts Priority (LOW, MEDIUM, HIGH, CRITICAL). Returns None if model unvailable."""
    model = load_model('priority_model.joblib')
    if not model: return None
    
    df = pd.DataFrame([task_data])
    pred = model.predict(df)
    return pred[0]

def predict_sla_breach(task_data: dict) -> float:
    """Predicts probability of SLA breach (0.0 to 1.0). Returns None if model unavailable."""
    model = load_model('sla_breach_model.joblib')
    if not model: return None
    
    df = pd.DataFrame([task_data])
    prob = model.predict_proba(df)[0][1] # Probability of class 1
    return float(prob)

def predict_duration(task_data: dict) -> float:
    """Predicts completion time in hours. Returns None if model unavailable."""
    model = load_model('duration_model.joblib')
    if not model: return None
    
    df = pd.DataFrame([task_data])
    pred = model.predict(df)
    return float(pred[0])

def predict_employee_performance(emp_data: dict) -> float:
    """Predicts average task duration for an employee based on stats."""
    model = load_model('employee_perf_model.joblib')
    if not model: return None
    
    df = pd.DataFrame([emp_data])
    pred = model.predict(df)
    return float(pred[0])
