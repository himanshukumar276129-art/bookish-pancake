"""
Vision Sign – Synthetic ISL Dataset Generator
==============================================
Generates realistic synthetic hand landmark data for training 
the ISL sign language recognition model.

Each sample is a set of 21 MediaPipe hand landmarks (x, y, z) 
representing a specific ISL gesture.

Based on actual ISL gesture definitions from:
- Indian Sign Language Research & Training Centre
- MediaPipe hand landmark geometry
"""

import numpy as np
import json
import os
import csv
import random
from pathlib import Path

# ============================================================
# ISL Gesture Definitions
# Each gesture is defined by target landmark positions
# normalized to [0,1] range matching MediaPipe output
# ============================================================

# MediaPipe Hand Landmark indices:
# 0: WRIST
# 1: THUMB_CMC, 2: THUMB_MCP, 3: THUMB_IP, 4: THUMB_TIP
# 5: INDEX_MCP, 6: INDEX_PIP, 7: INDEX_DIP, 8: INDEX_TIP
# 9: MIDDLE_MCP, 10: MIDDLE_PIP, 11: MIDDLE_DIP, 12: MIDDLE_TIP
# 13: RING_MCP, 14: RING_PIP, 15: RING_DIP, 16: RING_TIP
# 17: PINKY_MCP, 18: PINKY_PIP, 19: PINKY_DIP, 20: PINKY_TIP


class ISLGestureGenerator:
    """Generates synthetic hand landmark data for ISL signs."""
    
    def __init__(self, noise_level=0.012, num_augmentations=80):
        self.noise_level = noise_level
        self.num_augmentations = num_augmentations
        
        # Base hand skeleton (relaxed open hand, palm facing camera)
        # x: left-right, y: up-down (0=top, 1=bottom), z: depth
        self.base_hand = np.array([
            # WRIST
            [0.50, 0.90, 0.00],
            # THUMB: CMC, MCP, IP, TIP
            [0.38, 0.78, -0.02],
            [0.30, 0.68, -0.03],
            [0.25, 0.58, -0.03],
            [0.22, 0.48, -0.02],
            # INDEX: MCP, PIP, DIP, TIP
            [0.38, 0.55, -0.01],
            [0.36, 0.42, -0.01],
            [0.35, 0.32, -0.01],
            [0.35, 0.22, -0.01],
            # MIDDLE: MCP, PIP, DIP, TIP
            [0.46, 0.52, -0.01],
            [0.46, 0.38, -0.01],
            [0.46, 0.28, -0.01],
            [0.46, 0.18, -0.01],
            # RING: MCP, PIP, DIP, TIP
            [0.54, 0.54, -0.01],
            [0.55, 0.40, -0.01],
            [0.55, 0.30, -0.01],
            [0.56, 0.22, -0.01],
            # PINKY: MCP, PIP, DIP, TIP
            [0.62, 0.58, -0.01],
            [0.64, 0.46, -0.01],
            [0.65, 0.38, -0.01],
            [0.66, 0.30, -0.01],
        ], dtype=np.float64)
    
    def _curl_finger(self, landmarks, finger_idx, curl_amount=1.0):
        """
        Curl a finger by rotating segments toward the palm.
        finger_idx: 0=thumb, 1=index, 2=middle, 3=ring, 4=pinky
        curl_amount: 0=straight, 1=fully curled
        """
        lm = landmarks.copy()
        
        # Finger base indices
        bases = {
            0: (1, 2, 3, 4),      # thumb
            1: (5, 6, 7, 8),      # index
            2: (9, 10, 11, 12),   # middle
            3: (13, 14, 15, 16),  # ring
            4: (17, 18, 19, 20),  # pinky
        }
        
        mcp, pip, dip, tip = bases[finger_idx]
        
        if finger_idx == 0:  # Thumb curls differently
            # Thumb curls inward toward palm
            palm_center_x = (lm[0, 0] + lm[9, 0]) / 2
            palm_center_y = (lm[0, 1] + lm[9, 1]) / 2
            
            for idx in [2, 3, 4]:
                t = curl_amount * (idx - 1) / 3
                lm[idx, 0] += (palm_center_x - lm[idx, 0]) * t * 0.7
                lm[idx, 1] += (palm_center_y - lm[idx, 1]) * t * 0.5
                lm[idx, 2] -= curl_amount * 0.02
        else:
            # Regular fingers curl downward toward palm
            base_y = lm[mcp, 1]
            
            for i, idx in enumerate([pip, dip, tip]):
                t = curl_amount * (i + 1) / 3
                # Move toward wrist (increase y)
                target_y = base_y + 0.05 * (i + 1)
                lm[idx, 1] = lm[idx, 1] + (target_y - lm[idx, 1]) * t
                # Bring closer to palm x
                palm_x = lm[mcp, 0]
                lm[idx, 0] = lm[idx, 0] + (palm_x - lm[idx, 0]) * t * 0.3
                # Adjust depth
                lm[idx, 2] -= curl_amount * 0.015 * (i + 1)
        
        return lm
    
    def _extend_finger(self, landmarks, finger_idx):
        """Ensure a finger is straight and extended."""
        lm = landmarks.copy()
        bases = {
            0: (1, 2, 3, 4),
            1: (5, 6, 7, 8),
            2: (9, 10, 11, 12),
            3: (13, 14, 15, 16),
            4: (17, 18, 19, 20),
        }
        # Just return base (already extended)
        return lm
    
    def _spread_fingers(self, landmarks, finger_a, finger_b, spread=0.04):
        """Spread two fingers apart."""
        lm = landmarks.copy()
        tips = {0: 4, 1: 8, 2: 12, 3: 16, 4: 20}
        dips = {0: 3, 1: 7, 2: 11, 3: 15, 4: 19}
        
        tip_a, tip_b = tips[finger_a], tips[finger_b]
        dip_a, dip_b = dips[finger_a], dips[finger_b]
        
        lm[tip_a, 0] -= spread
        lm[dip_a, 0] -= spread * 0.5
        lm[tip_b, 0] += spread
        lm[dip_b, 0] += spread * 0.5
        
        return lm
    
    def _touch_fingers(self, landmarks, finger_a, finger_b):
        """Make two fingertips touch."""
        lm = landmarks.copy()
        tips = {0: 4, 1: 8, 2: 12, 3: 16, 4: 20}
        
        tip_a, tip_b = tips[finger_a], tips[finger_b]
        mid = (lm[tip_a] + lm[tip_b]) / 2
        lm[tip_a] = mid + np.random.normal(0, 0.005, 3)
        lm[tip_b] = mid - np.random.normal(0, 0.005, 3)
        
        return lm
    
    def _make_fist(self, landmarks):
        """Curl all fingers into a fist."""
        lm = landmarks.copy()
        for f in range(5):
            lm = self._curl_finger(lm, f, curl_amount=0.95)
        return lm
    
    def generate_gesture(self, label):
        """Generate landmark data for a specific ISL sign."""
        lm = self.base_hand.copy()
        
        # ============ ALPHABETS ============
        
        if label == 'A':
            # Fist with thumb alongside
            lm = self._make_fist(lm)
            lm[4, 0] = lm[5, 0] - 0.06  # thumb beside index
            lm[4, 1] = lm[5, 1]
            
        elif label == 'B':
            # 4 fingers extended, thumb tucked
            lm = self._curl_finger(lm, 0, 0.9)
            # Keep index, middle, ring, pinky straight
            
        elif label == 'C':
            # Curved hand (all fingers slightly curled, forming C shape)
            for f in range(5):
                lm = self._curl_finger(lm, f, 0.4)
            # Open the curve
            lm[4, 0] -= 0.05
            lm[8, 1] -= 0.03
            
        elif label == 'D':
            # Index up, others curled, thumb touches middle
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm = self._touch_fingers(lm, 0, 2)
            
        elif label == 'E':
            # All fingers curled, thumb over fingers
            lm = self._make_fist(lm)
            lm[4, 1] = lm[8, 1] - 0.04  # thumb over
            lm[4, 0] = (lm[8, 0] + lm[12, 0]) / 2
            
        elif label == 'F':
            # Thumb touches index tip, others extended
            lm = self._curl_finger(lm, 1, 0.6)
            lm = self._touch_fingers(lm, 0, 1)
            # Keep middle, ring, pinky extended
            
        elif label == 'G':
            # Thumb and index pointing sideways
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            # Rotate index to point sideways
            lm[8, 0] -= 0.12
            lm[7, 0] -= 0.08
            lm[4, 0] -= 0.10
            lm[3, 0] -= 0.06
            
        elif label == 'H':
            # Index and middle pointing sideways
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[8, 0] -= 0.10
            lm[12, 0] -= 0.08
            
        elif label == 'I':
            # Pinky extended, all others curled
            lm = self._curl_finger(lm, 0, 0.9)
            lm = self._curl_finger(lm, 1, 0.9)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            
        elif label == 'J':
            # Like I but with motion (pinky up, slight rotation)
            lm = self._curl_finger(lm, 0, 0.9)
            lm = self._curl_finger(lm, 1, 0.9)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm[20, 0] += 0.03  # slight offset for J motion
            lm[19, 0] += 0.02
            
        elif label == 'K':
            # Index and middle up, thumb between them
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[4, 0] = (lm[8, 0] + lm[12, 0]) / 2
            lm[4, 1] = lm[6, 1]
            
        elif label == 'L':
            # Thumb and index extended at right angle
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[4, 0] -= 0.12
            lm[3, 0] -= 0.08
            lm[4, 1] = lm[2, 1]  # thumb horizontal
            lm[3, 1] = lm[2, 1]
            
        elif label == 'M':
            # Fist with thumb under 3 fingers
            lm = self._make_fist(lm)
            lm[4, 1] = lm[14, 1] + 0.04  # thumb under ring
            lm[4, 0] = lm[14, 0]
            
        elif label == 'N':
            # Fist with thumb under 2 fingers
            lm = self._make_fist(lm)
            lm[4, 1] = lm[10, 1] + 0.04  # thumb under middle
            lm[4, 0] = lm[10, 0]
            
        elif label == 'O':
            # All fingertips touching thumb (circle)
            for f in range(1, 5):
                lm = self._curl_finger(lm, f, 0.5)
            lm = self._curl_finger(lm, 0, 0.3)
            # Bring tips together
            center = np.array([0.40, 0.50, -0.02])
            for tip_idx in [4, 8, 12]:
                lm[tip_idx] = center + np.random.normal(0, 0.01, 3)
                
        elif label == 'P':
            # Like K but pointing down
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            # Point fingers down
            lm[8, 1] += 0.20
            lm[7, 1] += 0.15
            lm[12, 1] += 0.18
            lm[11, 1] += 0.13
            
        elif label == 'Q':
            # Thumb and index pointing down
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[8, 1] += 0.20
            lm[4, 1] += 0.15
            
        elif label == 'R':
            # Index and middle crossed
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            # Cross fingers
            lm[8, 0] += 0.04
            lm[12, 0] -= 0.04
            
        elif label == 'S':
            # Fist with thumb over fingers
            lm = self._make_fist(lm)
            lm[4, 1] = (lm[6, 1] + lm[10, 1]) / 2
            lm[4, 0] = (lm[6, 0] + lm[10, 0]) / 2
            lm[4, 2] -= 0.03
            
        elif label == 'T':
            # Fist with thumb between index and middle
            lm = self._make_fist(lm)
            lm[4, 0] = (lm[6, 0] + lm[10, 0]) / 2
            lm[4, 1] = lm[6, 1] - 0.02
            lm[4, 2] -= 0.02
            
        elif label == 'U':
            # Index and middle together, extended
            lm = self._curl_finger(lm, 0, 0.8)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            # Bring index and middle close
            lm[8, 0] = (lm[8, 0] + lm[12, 0]) / 2 - 0.01
            lm[12, 0] = lm[8, 0] + 0.02
            
        elif label == 'V':
            # Index and middle spread (peace sign)
            lm = self._curl_finger(lm, 0, 0.8)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm = self._spread_fingers(lm, 1, 2, 0.06)
            
        elif label == 'W':
            # Index, middle, ring extended and spread
            lm = self._curl_finger(lm, 0, 0.8)
            lm = self._curl_finger(lm, 4, 0.9)
            lm = self._spread_fingers(lm, 1, 2, 0.03)
            lm = self._spread_fingers(lm, 2, 3, 0.03)
            
        elif label == 'X':
            # Index finger hooked
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm = self._curl_finger(lm, 1, 0.5)  # partially curled
            
        elif label == 'Y':
            # Thumb and pinky extended
            lm = self._curl_finger(lm, 1, 0.9)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm[4, 0] -= 0.10  # thumb out
            lm[3, 0] -= 0.06
            
        elif label == 'Z':
            # Index finger tracing Z (pointing position)
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[8, 0] += 0.05  # slight angle for Z
            
        # ============ COMMON WORDS ============
        
        elif label == 'Hello':
            # Open hand, all fingers extended (wave)
            pass  # base hand is already open
            
        elif label == 'Thank You':
            # Flat hand from chin outward
            # Similar to open hand but tilted
            lm[:, 1] += 0.05
            lm[0, 1] += 0.10
            
        elif label == 'Please':
            # Flat hand rubbing chest
            pass  # open hand, slight rotation
            
        elif label == 'Sorry':
            # Fist on chest, circular motion
            lm = self._make_fist(lm)
            lm[:, 0] += 0.05
            
        elif label == 'Yes':
            # Fist nodding (like S)
            lm = self._make_fist(lm)
            lm[4, 1] = lm[5, 1]
            lm[4, 0] = lm[5, 0] - 0.04
            
        elif label == 'No':
            # Index and middle snap to thumb
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[4, 0] = lm[8, 0]
            lm[4, 1] = lm[8, 1] + 0.02
            
        elif label == 'Help':
            # Thumb up on flat palm
            lm = self._make_fist(lm)
            # Extend thumb up
            lm[4, 1] = lm[2, 1] - 0.15
            lm[3, 1] = lm[2, 1] - 0.08
            lm[4, 0] = lm[2, 0]
            
        elif label == 'Water':
            # W sign touching chin
            lm = self._curl_finger(lm, 0, 0.8)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[:, 1] -= 0.08  # raise hand
            
        elif label == 'Food':
            # Fingers to mouth gesture
            for f in range(5):
                lm = self._curl_finger(lm, f, 0.5)
            lm[:, 1] -= 0.10
            
        elif label == 'Good':
            # Thumbs up
            lm = self._make_fist(lm)
            lm[4, 1] = lm[2, 1] - 0.20
            lm[3, 1] = lm[2, 1] - 0.12
            lm[4, 0] = lm[2, 0]
            
        elif label == 'Bad':
            # Open hand flipping from chin
            lm[:, 1] -= 0.05
            lm[0, 1] += 0.15
            
        elif label == 'Love':
            # ILY sign: thumb, index, pinky extended
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm[4, 0] -= 0.10
            lm[3, 0] -= 0.06
            
        elif label == 'Family':
            # F handshape, both hands circle
            lm = self._curl_finger(lm, 1, 0.6)
            lm = self._touch_fingers(lm, 0, 1)
            
        elif label == 'Friend':
            # Hooked index fingers linked
            lm = self._curl_finger(lm, 0, 0.5)
            lm = self._curl_finger(lm, 1, 0.4)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            
        elif label == 'School':
            # Clapping motion (flat hands)
            lm[:, 0] += 0.05
            
        elif label == 'Doctor':
            # D on wrist pulse point
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 2, 0.9)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            lm[:, 1] += 0.05
            
        elif label == 'Emergency':
            # E handshape, urgent motion
            lm = self._make_fist(lm)
            lm[4, 1] = lm[8, 1] - 0.04
            lm[:, 0] -= 0.05
            
        elif label == 'Name':
            # H sign (index + middle) tapping
            lm = self._curl_finger(lm, 0, 0.7)
            lm = self._curl_finger(lm, 3, 0.9)
            lm = self._curl_finger(lm, 4, 0.9)
            
        else:
            # Default: open hand
            pass
        
        return lm
    
    def augment_landmarks(self, landmarks):
        """Apply data augmentation to landmark data."""
        augmented = []
        
        for _ in range(self.num_augmentations):
            lm = landmarks.copy()
            
            # 1. Add Gaussian noise
            noise = np.random.normal(0, self.noise_level, lm.shape)
            lm += noise
            
            # 2. Random scaling (simulate hand distance from camera)
            scale = np.random.uniform(0.85, 1.15)
            center = lm.mean(axis=0)
            lm = center + (lm - center) * scale
            
            # 3. Random translation (simulate hand position)
            tx = np.random.uniform(-0.10, 0.10)
            ty = np.random.uniform(-0.10, 0.10)
            lm[:, 0] += tx
            lm[:, 1] += ty
            
            # 4. Random rotation (simulate hand tilt)
            angle = np.random.uniform(-0.15, 0.15)  # radians
            cos_a, sin_a = np.cos(angle), np.sin(angle)
            cx, cy = center[0], center[1]
            new_x = cos_a * (lm[:, 0] - cx) - sin_a * (lm[:, 1] - cy) + cx
            new_y = sin_a * (lm[:, 0] - cx) + cos_a * (lm[:, 1] - cy) + cy
            lm[:, 0] = new_x
            lm[:, 1] = new_y
            
            # 5. Random depth variation
            lm[:, 2] += np.random.uniform(-0.02, 0.02)
            
            # 6. Mirror (left/right hand) with 30% probability
            if np.random.random() < 0.3:
                lm[:, 0] = 1.0 - lm[:, 0]
            
            # Clip to valid range
            lm = np.clip(lm, 0.0, 1.0)
            
            augmented.append(lm)
        
        return augmented
    
    def extract_features(self, landmarks):
        """
        Extract 63 raw features + 30 engineered features = 93 total features.
        """
        # Raw features: 21 landmarks × 3 coordinates = 63
        raw = landmarks.flatten()
        
        # Engineered features
        features = list(raw)
        
        # Distances from each fingertip to wrist
        wrist = landmarks[0]
        for tip_idx in [4, 8, 12, 16, 20]:
            d = np.linalg.norm(landmarks[tip_idx] - wrist)
            features.append(d)
        
        # Distances between consecutive fingertips
        tip_indices = [4, 8, 12, 16, 20]
        for i in range(len(tip_indices) - 1):
            d = np.linalg.norm(landmarks[tip_indices[i]] - landmarks[tip_indices[i+1]])
            features.append(d)
        
        # Thumb-to-finger distances
        thumb_tip = landmarks[4]
        for tip_idx in [8, 12, 16, 20]:
            d = np.linalg.norm(thumb_tip - landmarks[tip_idx])
            features.append(d)
        
        # Finger angles (at PIP joints)
        angle_joints = [
            (5, 6, 8),     # Index
            (9, 10, 12),   # Middle
            (13, 14, 16),  # Ring
            (17, 18, 20),  # Pinky
        ]
        for a, b, c in angle_joints:
            ba = landmarks[a] - landmarks[b]
            bc = landmarks[c] - landmarks[b]
            cos_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-7)
            angle = np.arccos(np.clip(cos_angle, -1, 1))
            features.append(angle)
        
        # Palm dimensions
        palm_width = np.linalg.norm(landmarks[5] - landmarks[17])
        palm_height = np.linalg.norm(landmarks[0] - landmarks[9])
        features.append(palm_width)
        features.append(palm_height)
        features.append(palm_width / (palm_height + 1e-7))  # aspect ratio
        
        # Hand openness (avg tip distance from palm center)
        palm_center = (landmarks[0] + landmarks[9]) / 2
        tip_dists = [np.linalg.norm(landmarks[i] - palm_center) for i in tip_indices]
        features.append(np.mean(tip_dists))
        features.append(np.std(tip_dists))
        
        # Finger states (binary: extended=1, curled=0)
        # Thumb
        if landmarks[5].x if hasattr(landmarks[5], 'x') else landmarks[5][0] > wrist[0]:
            features.append(1.0 if landmarks[4][0] > landmarks[3][0] else 0.0)
        else:
            features.append(1.0 if landmarks[4][0] < landmarks[3][0] else 0.0)
        
        # Other fingers
        pip_indices = [6, 10, 14, 18]
        for tip_i, pip_i in zip([8, 12, 16, 20], pip_indices):
            features.append(1.0 if landmarks[tip_i][1] < landmarks[pip_i][1] else 0.0)
        
        # Total finger count
        features.append(sum(features[-5:]))
        
        return np.array(features, dtype=np.float32)


def generate_full_dataset(output_dir='dataset', samples_per_class=80):
    """Generate complete training dataset."""
    
    os.makedirs(output_dir, exist_ok=True)
    
    # All ISL labels
    labels = [
        # Alphabets
        'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J',
        'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T',
        'U', 'V', 'W', 'X', 'Y', 'Z',
        # Common words
        'Hello', 'Thank You', 'Please', 'Sorry', 'Yes', 'No',
        'Help', 'Water', 'Food', 'Good', 'Bad', 'Love',
        'Family', 'Friend', 'School', 'Doctor', 'Emergency', 'Name',
    ]
    
    generator = ISLGestureGenerator(
        noise_level=0.012,
        num_augmentations=samples_per_class
    )
    
    all_features = []
    all_labels = []
    all_raw_landmarks = []
    
    print("=" * 60)
    print("Vision Sign - ISL Dataset Generator")
    print("=" * 60)
    print(f"Classes: {len(labels)}")
    print(f"Samples per class: {samples_per_class}")
    print(f"Total samples: {len(labels) * samples_per_class}")
    print("=" * 60)
    
    for label in labels:
        print(f"  Generating: {label:15s}", end="")
        
        # Generate base gesture
        base_landmarks = generator.generate_gesture(label)
        
        # Augment
        augmented = generator.augment_landmarks(base_landmarks)
        
        for lm in augmented:
            # Extract features
            features = generator.extract_features(lm)
            all_features.append(features)
            all_labels.append(label)
            all_raw_landmarks.append(lm.flatten().tolist())
        
        print(f"  OK {samples_per_class} samples")
    
    # Convert to numpy arrays
    X = np.array(all_features, dtype=np.float32)
    y = np.array(all_labels)
    
    # Save label mapping
    unique_labels = sorted(set(all_labels), key=lambda x: (len(x) > 1, x))
    label_to_idx = {label: idx for idx, label in enumerate(unique_labels)}
    idx_to_label = {idx: label for label, idx in label_to_idx.items()}
    
    y_encoded = np.array([label_to_idx[l] for l in all_labels], dtype=np.int32)
    
    # Save dataset
    np.save(os.path.join(output_dir, 'X_features.npy'), X)
    np.save(os.path.join(output_dir, 'y_labels.npy'), y_encoded)
    
    with open(os.path.join(output_dir, 'label_map.json'), 'w') as f:
        json.dump({
            'label_to_idx': label_to_idx,
            'idx_to_label': {str(k): v for k, v in idx_to_label.items()},
            'num_classes': len(unique_labels),
            'num_features': X.shape[1],
            'labels': unique_labels,
        }, f, indent=2)
    
    # Save as CSV too (for inspection)
    csv_path = os.path.join(output_dir, 'dataset.csv')
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        header = [f'f{i}' for i in range(X.shape[1])] + ['label', 'label_idx']
        writer.writerow(header)
        for features, label, idx in zip(X, all_labels, y_encoded):
            writer.writerow(list(features) + [label, idx])
    
    # Save raw landmarks too
    with open(os.path.join(output_dir, 'raw_landmarks.json'), 'w') as f:
        json.dump({
            'landmarks': all_raw_landmarks[:100],  # save first 100 for reference
            'labels': all_labels[:100],
        }, f)
    
    print("\n" + "=" * 60)
    print(f"Dataset generated successfully!")
    print(f"   Features shape: {X.shape}")
    print(f"   Labels shape: {y_encoded.shape}")
    print(f"   Num classes: {len(unique_labels)}")
    print(f"   Feature dimension: {X.shape[1]}")
    print(f"   Saved to: {os.path.abspath(output_dir)}/")
    print("=" * 60)
    
    return X, y_encoded, label_to_idx, idx_to_label


if __name__ == '__main__':
    generate_full_dataset(
        output_dir='dataset',
        samples_per_class=150  # 150 × 44 classes = 6,600 total samples
    )
