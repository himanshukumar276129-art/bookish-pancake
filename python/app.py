"""
Vision Sign – Flask AI Server (v2 - Trained Model)
=====================================================
Production-ready Flask server using the trained TensorFlow
model for ISL sign language detection.

Falls back to rule-based prediction if model is not found.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
import json
import os
import math
import joblib
import logging

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('VisionSign')

# ============================================================
# Model Loading
# ============================================================

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'trained_model')
MODEL = None
MODEL_TYPE = None # 'tf' or 'sklearn'
SCALER_PARAMS = None
LABEL_MAP = None
USE_TRAINED_MODEL = False


def load_model():
    """Load the trained model (TF or Sklearn)."""
    global MODEL, MODEL_TYPE, SCALER_PARAMS, LABEL_MAP, USE_TRAINED_MODEL
    
    tf_model_path = os.path.join(MODEL_DIR, 'isl_model.h5')
    rf_model_path = os.path.join(MODEL_DIR, 'isl_model.joblib')
    scaler_path = os.path.join(MODEL_DIR, 'scaler_params.json')
    label_path = os.path.join(MODEL_DIR, 'model_metadata.json')
    rf_label_path = os.path.join(MODEL_DIR, 'rf_metadata.json')
    
    # Check for Random Forest first (more compatible)
    if os.path.exists(rf_model_path):
        try:
            MODEL = joblib.load(rf_model_path)
            MODEL_TYPE = 'sklearn'
            USE_TRAINED_MODEL = True
            logger.info(f"Random Forest model loaded: {rf_model_path}")
            
            if os.path.exists(rf_label_path):
                with open(rf_label_path, 'r') as f:
                    LABEL_MAP = json.load(f)
            return True
        except Exception as e:
            logger.error(f"❌ RF model loading failed: {e}")

    # Fallback to TensorFlow
    if os.path.exists(tf_model_path):
        try:
            import tensorflow as tf
            tf.get_logger().setLevel('ERROR')
            MODEL = tf.keras.models.load_model(tf_model_path)
            MODEL_TYPE = 'tf'
            USE_TRAINED_MODEL = True
            logger.info(f"TensorFlow model loaded: {tf_model_path}")
            
            if os.path.exists(label_path):
                with open(label_path, 'r') as f:
                    LABEL_MAP = json.load(f)
            
            if os.path.exists(scaler_path):
                with open(scaler_path, 'r') as f:
                    SCALER_PARAMS = json.load(f)
            return True
        except Exception as e:
            logger.error(f"❌ TF model loading failed: {e}")
    
    logger.warning("No trained models found. Using rule-based fallback.")
    return False


# ============================================================
# Feature Extraction (matches training pipeline)
# ============================================================

def extract_features(landmarks):
    """
    Extract features from 21 hand landmarks.
    Must match the exact feature extraction used during training.
    Returns numpy array of features.
    """
    if len(landmarks) < 21:
        return None
    
    # Convert to numpy array
    lm = np.array([[p.get('x', 0), p.get('y', 0), p.get('z', 0)] for p in landmarks])
    
    # Raw 63 features
    features = list(lm.flatten())
    
    # Tip-to-wrist distances (5)
    wrist = lm[0]
    for tip_idx in [4, 8, 12, 16, 20]:
        features.append(np.linalg.norm(lm[tip_idx] - wrist))
    
    # Consecutive tip distances (4)
    tips = [4, 8, 12, 16, 20]
    for i in range(len(tips) - 1):
        features.append(np.linalg.norm(lm[tips[i]] - lm[tips[i+1]]))
    
    # Thumb-to-finger distances (4)
    for tip_idx in [8, 12, 16, 20]:
        features.append(np.linalg.norm(lm[4] - lm[tip_idx]))
    
    # Finger angles at PIP joints (4)
    angle_joints = [(5,6,8), (9,10,12), (13,14,16), (17,18,20)]
    for a, b, c in angle_joints:
        ba = lm[a] - lm[b]
        bc = lm[c] - lm[b]
        cos_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-7)
        features.append(np.arccos(np.clip(cos_angle, -1, 1)))
    
    # Palm dimensions (3)
    palm_width = np.linalg.norm(lm[5] - lm[17])
    palm_height = np.linalg.norm(lm[0] - lm[9])
    features.append(palm_width)
    features.append(palm_height)
    features.append(palm_width / (palm_height + 1e-7))
    
    # Hand openness (2)
    palm_center = (lm[0] + lm[9]) / 2
    tip_dists = [np.linalg.norm(lm[i] - palm_center) for i in tips]
    features.append(np.mean(tip_dists))
    features.append(np.std(tip_dists))
    
    # Finger states (5 + 1 count)
    # Thumb
    if lm[5][0] > lm[0][0]:
        features.append(1.0 if lm[4][0] > lm[3][0] else 0.0)
    else:
        features.append(1.0 if lm[4][0] < lm[3][0] else 0.0)
    
    for tip, pip in zip([8, 12, 16, 20], [6, 10, 14, 18]):
        features.append(1.0 if lm[tip][1] < lm[pip][1] else 0.0)
    
    features.append(sum(features[-5:]))
    
    return np.array(features, dtype=np.float32)


def scale_features(features):
    """Apply StandardScaler transformation."""
    if SCALER_PARAMS is None:
        return features
    
    mean = np.array(SCALER_PARAMS['mean'])
    scale = np.array(SCALER_PARAMS['scale'])
    
    # Ensure same length
    if len(features) != len(mean):
        logger.warning(f"Feature length mismatch: {len(features)} vs {len(mean)}")
        # Pad or truncate
        if len(features) < len(mean):
            features = np.pad(features, (0, len(mean) - len(features)))
        else:
            features = features[:len(mean)]
    
    return (features - mean) / (scale + 1e-7)


# ============================================================
# Prediction
# ============================================================

def predict_with_model(landmarks):
    """Predict using the trained model (TF or Sklearn)."""
    features = extract_features(landmarks)
    if features is None:
        return 'unknown', 0.0, []
    
    if MODEL_TYPE == 'tf':
        # Scale for TF
        features_scaled = scale_features(features)
        X = features_scaled.reshape(1, -1)
        predictions = MODEL.predict(X, verbose=0)[0]
    else:
        # Sklearn (Random Forest) usually doesn't need scaling, but we use raw features
        X = features.reshape(1, -1)
        predictions = MODEL.predict_proba(X)[0]
    
    # Get top predictions
    top_k = 5
    top_indices = predictions.argsort()[-top_k:][::-1]
    
    # Use index to label map from metadata or dataset
    dataset_label_path = os.path.join(os.path.dirname(__file__), 'dataset', 'label_map.json')
    local_map = LABEL_MAP
    if not local_map and os.path.exists(dataset_label_path):
        with open(dataset_label_path, 'r') as f:
            local_map = json.load(f)

    idx_to_label = local_map.get('idx_to_label', {})
    
    top_predictions = []
    for idx in top_indices:
        label = idx_to_label.get(str(idx), f'class_{idx}')
        conf = float(predictions[idx])
        top_predictions.append({'label': label, 'confidence': round(conf, 4)})
    
    best_label = top_predictions[0]['label']
    best_conf = top_predictions[0]['confidence']
    
    return best_label, best_conf, top_predictions


def predict_rule_based(landmarks):
    """Fallback rule-based prediction."""
    if len(landmarks) < 21:
        return 'unknown', 0.0, []
    
    # Get finger states
    fingers = get_finger_states(landmarks)
    finger_count = sum(fingers)
    
    thumb_index = dist(landmarks[4], landmarks[8])
    index_middle = dist(landmarks[8], landmarks[12])
    hand_openness = avg_tip_dist(landmarks)
    
    prediction = 'unknown'
    confidence = 0.0
    
    if finger_count == 5 and hand_openness > 0.15:
        prediction, confidence = 'Hello', 0.92
    elif fingers == [1, 1, 0, 0, 1]:
        prediction, confidence = 'Love', 0.90
    elif finger_count == 0 and hand_openness < 0.08:
        prediction, confidence = 'Yes', 0.75
    elif fingers == [1, 1, 0, 0, 0]:
        prediction, confidence = 'L', 0.85
    elif fingers == [0, 1, 1, 0, 0]:
        if index_middle > 0.06:
            prediction, confidence = 'V', 0.88
        else:
            prediction, confidence = 'U', 0.80
    elif fingers == [0, 1, 1, 1, 0]:
        prediction, confidence = 'W', 0.85
    elif fingers == [0, 1, 1, 1, 1]:
        prediction, confidence = 'B', 0.85
    elif fingers == [0, 1, 0, 0, 0]:
        prediction, confidence = 'D', 0.82
    elif fingers == [0, 0, 0, 0, 1]:
        prediction, confidence = 'I', 0.82
    elif fingers == [1, 0, 0, 0, 1]:
        prediction, confidence = 'Y', 0.85
    elif fingers == [1, 1, 1, 0, 0]:
        prediction, confidence = 'K', 0.78
    elif fingers == [1, 0, 1, 1, 1]:
        prediction, confidence = 'F', 0.80
    elif finger_count == 0:
        prediction, confidence = 'S', 0.68
    elif thumb_index < 0.04:
        prediction, confidence = 'O', 0.75
    else:
        fmap = {0: 'S', 1: 'D', 2: 'V', 3: 'W', 4: 'B', 5: 'Hello'}
        prediction = fmap.get(finger_count, 'unknown')
        confidence = 0.50
    
    return prediction, confidence, [{'label': prediction, 'confidence': round(confidence, 4)}]


def get_finger_states(landmarks):
    """Determine which fingers are extended."""
    wrist_x = landmarks[0].get('x', 0)
    fingers = []
    
    # Thumb
    if landmarks[5].get('x', 0) > wrist_x:
        fingers.append(1 if landmarks[4].get('x', 0) > landmarks[3].get('x', 0) else 0)
    else:
        fingers.append(1 if landmarks[4].get('x', 0) < landmarks[3].get('x', 0) else 0)
    
    for tip, pip in zip([8, 12, 16, 20], [6, 10, 14, 18]):
        fingers.append(1 if landmarks[tip].get('y', 0) < landmarks[pip].get('y', 0) else 0)
    
    return fingers


def dist(p1, p2):
    return math.sqrt(
        (p1.get('x',0) - p2.get('x',0))**2 +
        (p1.get('y',0) - p2.get('y',0))**2 +
        (p1.get('z',0) - p2.get('z',0))**2
    )


def avg_tip_dist(landmarks):
    palm = {
        'x': (landmarks[0].get('x',0) + landmarks[9].get('x',0)) / 2,
        'y': (landmarks[0].get('y',0) + landmarks[9].get('y',0)) / 2,
        'z': (landmarks[0].get('z',0) + landmarks[9].get('z',0)) / 2,
    }
    return sum(dist(landmarks[i], palm) for i in [4,8,12,16,20]) / 5


# ============================================================
# Sentence Builder
# ============================================================

class SentenceBuilder:
    def __init__(self):
        self.signs = []
        self.sentence = ''
        self.last_sign = ''
        self.repeat_count = 0
        self.stability = 3

    def add(self, sign, confidence):
        if confidence < 0.5:
            return self.sentence
        if sign == self.last_sign:
            self.repeat_count += 1
        else:
            if self.repeat_count >= self.stability and self.last_sign:
                self.signs.append(self.last_sign)
                self.sentence = self._build()
            self.last_sign = sign
            self.repeat_count = 1
        return self.sentence

    def _build(self):
        if not self.signs:
            return ''
        words = []
        current = ''
        for s in self.signs:
            if len(s) == 1:
                current += s
            else:
                if current:
                    words.append(current.capitalize())
                    current = ''
                words.append(s)
        if current:
            words.append(current.capitalize())
        sentence = ' '.join(words)
        if sentence:
            sentence = sentence[0].upper() + sentence[1:]
        return sentence

    def clear(self):
        self.signs = []
        self.sentence = ''
        self.last_sign = ''
        self.repeat_count = 0


sentence_builder = SentenceBuilder()


# ============================================================
# ISL Gesture Data (for text-to-sign)
# ============================================================

ISL_GESTURES = {
    'A': {'fingers': [0,0,0,0,0]}, 'B': {'fingers': [0,1,1,1,1]},
    'C': {'fingers': [1,1,0,0,0]}, 'D': {'fingers': [0,1,0,0,0]},
    'E': {'fingers': [0,0,0,0,0]}, 'F': {'fingers': [1,0,1,1,1]},
    'G': {'fingers': [1,1,0,0,0]}, 'H': {'fingers': [0,1,1,0,0]},
    'I': {'fingers': [0,0,0,0,1]}, 'J': {'fingers': [0,0,0,0,1]},
    'K': {'fingers': [1,1,1,0,0]}, 'L': {'fingers': [1,1,0,0,0]},
    'M': {'fingers': [0,0,0,0,0]}, 'N': {'fingers': [0,0,0,0,0]},
    'O': {'fingers': [0,0,0,0,0]}, 'P': {'fingers': [1,1,1,0,0]},
    'Q': {'fingers': [1,1,0,0,0]}, 'R': {'fingers': [0,1,1,0,0]},
    'S': {'fingers': [0,0,0,0,0]}, 'T': {'fingers': [0,0,0,0,0]},
    'U': {'fingers': [0,1,1,0,0]}, 'V': {'fingers': [0,1,1,0,0]},
    'W': {'fingers': [0,1,1,1,0]}, 'X': {'fingers': [0,1,0,0,0]},
    'Y': {'fingers': [1,0,0,0,1]}, 'Z': {'fingers': [0,1,0,0,0]},
    'Hello': {'fingers': [1,1,1,1,1]}, 'Thank You': {'fingers': [1,1,1,1,1]},
    'Yes': {'fingers': [0,0,0,0,0]}, 'No': {'fingers': [1,1,0,0,0]},
    'Please': {'fingers': [1,1,1,1,1]}, 'Sorry': {'fingers': [0,0,0,0,0]},
    'Help': {'fingers': [0,0,0,0,0]}, 'Love': {'fingers': [1,1,0,0,1]},
    'Good': {'fingers': [1,1,1,1,1]}, 'Bad': {'fingers': [1,1,1,1,1]},
    'Water': {'fingers': [0,1,1,1,0]}, 'Food': {'fingers': [0,0,0,0,0]},
    'Family': {'fingers': [1,0,1,1,1]}, 'Friend': {'fingers': [0,1,0,0,0]},
    'School': {'fingers': [1,1,1,1,1]}, 'Doctor': {'fingers': [0,1,0,0,0]},
    'Emergency': {'fingers': [0,0,0,0,0]}, 'Name': {'fingers': [0,1,1,0,0]},
}


# ============================================================
# API Routes
# ============================================================

@app.route('/api/detect-sign', methods=['POST'])
def detect_sign():
    """Detect ISL sign from hand landmarks."""
    try:
        data = request.get_json()
        landmarks = data.get('landmarks', [])
        
        if not landmarks or len(landmarks) < 21:
            return jsonify({
                'prediction': 'unknown',
                'confidence': 0,
                'message': 'Invalid landmark data (need 21 points)'
            }), 400
        
        # Use trained model or fallback
        if USE_TRAINED_MODEL and MODEL is not None:
            prediction, confidence, top_predictions = predict_with_model(landmarks)
            model_type = 'trained_neural_network'
        else:
            prediction, confidence, top_predictions = predict_rule_based(landmarks)
            model_type = 'rule_based_fallback'
        
        # Update sentence
        sentence = sentence_builder.add(prediction, confidence)
        fingers = get_finger_states(landmarks)
        
        return jsonify({
            'prediction': prediction,
            'confidence': round(confidence, 4),
            'sentence': sentence,
            'fingers': fingers,
            'top_predictions': top_predictions,
            'model_type': model_type,
            'model_version': 'v2.0-trained' if USE_TRAINED_MODEL else 'v1.0-rules',
        })
        
    except Exception as e:
        logger.error(f"Detection error: {e}")
        return jsonify({
            'prediction': 'error',
            'confidence': 0,
            'message': str(e)
        }), 500


@app.route('/api/detect-sign/reset', methods=['POST'])
def reset_sentence():
    sentence_builder.clear()
    return jsonify({'success': True, 'message': 'Sentence cleared'})


@app.route('/api/text-to-sign', methods=['POST'])
def text_to_sign():
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        if not text:
            return jsonify({'error': 'Text required'}), 400
        
        words = text.lower().split()
        sequence = []
        
        for word in words:
            matched = next((k for k in ISL_GESTURES if k.lower() == word), None)
            if matched:
                g = ISL_GESTURES[matched]
                sequence.append({
                    'type': 'word', 'label': matched,
                    'fingers': g['fingers'], 'duration': 1000
                })
            else:
                for letter in word.upper():
                    if letter in ISL_GESTURES:
                        g = ISL_GESTURES[letter]
                        sequence.append({
                            'type': 'letter', 'label': letter,
                            'fingers': g['fingers'], 'duration': 600
                        })
                sequence.append({'type': 'pause', 'label': ' ', 'duration': 400})
        
        return jsonify({
            'input_text': text,
            'sign_sequence': sequence,
            'total_signs': len(sequence),
            'total_duration': sum(s.get('duration', 0) for s in sequence)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/speech', methods=['POST'])
def speech():
    data = request.get_json()
    return jsonify({
        'use_browser_tts': True,
        'text': data.get('text', ''),
        'lang': data.get('lang', 'en'),
    })


@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'Vision Sign AI Server',
        'version': '2.0.0',
        'model_loaded': USE_TRAINED_MODEL,
        'model_type': 'Trained Neural Network' if USE_TRAINED_MODEL else 'Rule-Based Classifier',
        'num_classes': LABEL_MAP.get('num_classes', 0) if LABEL_MAP else 44,
        'test_accuracy': LABEL_MAP.get('test_accuracy', 'N/A') if LABEL_MAP else 'N/A',
    })


@app.route('/api/signs', methods=['GET'])
def get_signs():
    signs = [{'label': k, 'fingers': v['fingers'],
              'category': 'alphabet' if len(k) == 1 else 'word'}
             for k, v in ISL_GESTURES.items()]
    return jsonify({'signs': signs, 'total': len(signs)})


@app.route('/api/model-info', methods=['GET'])
def model_info():
    """Get detailed model information."""
    info = {
        'model_loaded': USE_TRAINED_MODEL,
        'model_dir': MODEL_DIR,
    }
    
    if USE_TRAINED_MODEL and LABEL_MAP:
        info.update({
            'model_name': LABEL_MAP.get('model_name', 'Unknown'),
            'num_classes': LABEL_MAP.get('num_classes', 0),
            'num_features': LABEL_MAP.get('num_features', 0),
            'test_accuracy': LABEL_MAP.get('test_accuracy', 0),
            'test_top3_accuracy': LABEL_MAP.get('test_top3_accuracy', 0),
            'total_params': LABEL_MAP.get('total_params', 0),
            'labels': LABEL_MAP.get('labels', []),
            'architecture': LABEL_MAP.get('architecture', ''),
        })
    
    return jsonify(info)


# ============================================================
# Startup
# ============================================================

# Load model on startup
load_model()

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🤟 Vision Sign AI Server v2.0")
    print("=" * 60)
    print(f"📡 Server:  http://localhost:5000")
    print(f"🧠 Model:   {'Trained Neural Network ✅' if USE_TRAINED_MODEL else 'Rule-Based Fallback ⚠️'}")
    if LABEL_MAP:
        print(f"📊 Classes: {LABEL_MAP.get('num_classes', '?')}")
        acc = LABEL_MAP.get('test_accuracy', None)
        if acc:
            print(f"🎯 Test Acc: {acc * 100:.1f}%")
    print("=" * 60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
