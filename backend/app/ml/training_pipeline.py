import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
import logging

from app.ml.feature_engineering import extract_task_features
from app.models.domain import Task, Employee

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_models")

def train_and_save_models(db):
    """
    Fetches historical data, trains ML models, and saves them to disk.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    tasks = db.query(Task).all()
    employees = db.query(Employee).all()
    
    if len(tasks) < 5:
        logger.warning("Not enough data to train meaningful ML models. Skipping training.")
        return False
        
    df = extract_task_features(tasks, employees)
    
    # 1. Priority Prediction Model (Text + Numerics -> Priority)
    # Target: priority
    # Features: title, description, desc_len, title_len, emp_exp
    train_priority_model(df)
    
    # 2. SLA Breach Prediction Model (Binary Classification)
    # Target: is_sla_breach
    train_sla_breach_model(df)
    
    # 3. Duration Prediction Model (Regression)
    # Target: duration_hours
    train_duration_model(df)
    
    # 4. Employee Performance Predictor
    train_employee_perf_model(df)
    
    logger.info("Successfully trained and saved all ML models.")
    return True

def build_preprocessor():
    text_features = 'description'
    numeric_features = ['desc_len', 'title_len', 'emp_exp', 'emp_skills_len']
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('text', TfidfVectorizer(max_features=100, stop_words='english'), text_features),
            ('num', StandardScaler(), numeric_features)
        ],
        remainder='drop'
    )
    return preprocessor

def train_priority_model(df):
    if df['priority'].nunique() < 2:
        return
    
    X = df[['description', 'desc_len', 'title_len', 'emp_exp', 'emp_skills_len']]
    y = df['priority']
    
    pipeline = Pipeline([
        ('preprocessor', build_preprocessor()),
        ('classifier', RandomForestClassifier(n_estimators=50, random_state=42))
    ])
    
    pipeline.fit(X, y)
    joblib.dump(pipeline, os.path.join(MODEL_DIR, 'priority_model.joblib'))

def train_sla_breach_model(df):
    if df['is_sla_breach'].nunique() < 2:
        return
        
    X = df[['description', 'desc_len', 'title_len', 'emp_exp', 'emp_skills_len']]
    y = df['is_sla_breach']
    
    pipeline = Pipeline([
        ('preprocessor', build_preprocessor()),
        ('classifier', LogisticRegression(random_state=42, class_weight='balanced'))
    ])
    
    pipeline.fit(X, y)
    joblib.dump(pipeline, os.path.join(MODEL_DIR, 'sla_breach_model.joblib'))

def train_duration_model(df):
    # Only train on completed tasks
    completed_df = df.dropna(subset=['duration_hours'])
    if len(completed_df) < 5:
        return
        
    X = completed_df[['description', 'desc_len', 'title_len', 'emp_exp', 'emp_skills_len']]
    y = completed_df['duration_hours']
    
    pipeline = Pipeline([
        ('preprocessor', build_preprocessor()),
        ('regressor', RandomForestRegressor(n_estimators=50, random_state=42))
    ])
    
    pipeline.fit(X, y)
    joblib.dump(pipeline, os.path.join(MODEL_DIR, 'duration_model.joblib'))

def train_employee_perf_model(df):
    # E.g. Predicting completion time purely based on employee stats
    completed_df = df.dropna(subset=['duration_hours'])
    if len(completed_df) < 5:
        return
        
    X = completed_df[['emp_exp', 'emp_skills_len']]
    y = completed_df['duration_hours']
    
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('regressor', LinearRegression())
    ])
    
    pipeline.fit(X, y)
    joblib.dump(pipeline, os.path.join(MODEL_DIR, 'employee_perf_model.joblib'))
