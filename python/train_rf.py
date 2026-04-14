"""
Vision Sign – Random Forest ISL Classifier Training
===================================================
Uses Scikit-Learn's Random Forest for high-speed, light-weight
ISL sign recognition. Perfect for CPU-only environments.

Pros:
- Very fast training and inference
- No TensorFlow/GPU dependency
- Excellent accuracy for hand landmark feature vectors
"""

import os
import json
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

def train_rf(dataset_dir='dataset', model_dir='trained_model'):
    print("=" * 60)
    print("Vision Sign - Random Forest Training")
    print("=" * 60)

    # 1. Load Dataset
    if not os.path.exists(os.path.join(dataset_dir, 'X_features.npy')):
        print("❌ Dataset not found! Run generate_dataset.py first.")
        return

    X = np.load(os.path.join(dataset_dir, 'X_features.npy'))
    y = np.load(os.path.join(dataset_dir, 'y_labels.npy'))

    with open(os.path.join(dataset_dir, 'label_map.json'), 'r') as f:
        label_map = json.load(f)

    labels = label_map['labels']
    idx_to_label = label_map['idx_to_label']

    print(f"Samples: {X.shape[0]}")
    print(f"Features: {X.shape[1]}")
    print(f"Classes: {len(labels)}")

    # 2. Split Data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # 3. Train Random Forest
    print("Training Random Forest...")
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=20,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1 # Use all cores
    )

    rf.fit(X_train, y_train)

    # 4. Evaluate
    y_pred = rf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print(f"\nTraining Complete!")
    print(f"Test Accuracy: {acc * 100:.2f}%")

    # Cross-validation
    cv_scores = cross_val_score(rf, X, y, cv=5)
    print(f"5-Fold CV Accuracy: {cv_scores.mean() * 100:.2f}% (+/- {cv_scores.std() * 2:.2f})")

    # 5. Save Model
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, 'isl_model.joblib')
    joblib.dump(rf, model_path)
    print(f"Model saved to: {model_path}")

    # 6. Detailed Report
    target_names = [idx_to_label[str(i)] for i in range(len(labels))]
    report = classification_report(y_test, y_pred, target_names=target_names)
    print("\nClassification Report:")
    print("-" * 60)
    print(report)

    # 7. Metadata
    metadata = {
        'model_type': 'Random Forest',
        'n_estimators': 100,
        'accuracy': float(acc),
        'num_features': X.shape[1],
        'num_classes': len(labels),
        'labels': labels
    }
    with open(os.path.join(model_dir, 'rf_metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # 8. Confusion Matrix Visualization
    plt.figure(figsize=(15, 12))
    cm = confusion_matrix(y_test, y_pred)
    sns.heatmap(cm, annot=False, cmap='Blues', xticklabels=target_names, yticklabels=target_names)
    plt.title('ISL Confusion Matrix (Random Forest)')
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.savefig(os.path.join(model_dir, 'confusion_matrix.png'))
    print(f"Confusion matrix saved to {model_dir}/confusion_matrix.png")

if __name__ == '__main__':
    train_rf()
