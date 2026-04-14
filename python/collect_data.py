"""
Vision Sign – Real-Time Data Collector
=======================================
Collects hand landmark data from webcam using MediaPipe
for training the ISL sign language model.

Usage:
  python collect_data.py

Controls:
  - Press a letter key (A-Z) to set the current label
  - Press SPACE to start/stop recording
  - Press 'c' to clear current session data
  - Press 's' to save dataset
  - Press 'q' to quit

Each recording captures hand landmarks at ~30 FPS.
"""

import cv2
import mediapipe as mp
import numpy as np
import json
import os
import time
import csv
from datetime import datetime


class DataCollector:
    """Collects hand landmark data from webcam."""
    
    def __init__(self, output_dir='collected_data'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5,
        )
        
        # State
        self.current_label = 'A'
        self.recording = False
        self.collected_data = {}  # label -> list of landmark arrays
        self.frame_count = 0
        self.total_samples = 0
        
        # Predefined labels
        self.alphabet_labels = list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        self.word_labels = [
            'Hello', 'Thank You', 'Please', 'Sorry', 'Yes', 'No',
            'Help', 'Water', 'Food', 'Good', 'Bad', 'Love',
            'Family', 'Friend', 'School', 'Doctor', 'Emergency', 'Name',
        ]
        self.all_labels = self.alphabet_labels + self.word_labels
        self.word_index = 0
        
    def extract_features(self, landmarks_list):
        """Extract features from MediaPipe landmarks."""
        landmarks = np.array([[lm.x, lm.y, lm.z] for lm in landmarks_list])
        
        # Raw 63 features
        raw = landmarks.flatten()
        features = list(raw)
        
        # Tip-to-wrist distances
        wrist = landmarks[0]
        for tip_idx in [4, 8, 12, 16, 20]:
            features.append(np.linalg.norm(landmarks[tip_idx] - wrist))
        
        # Consecutive tip distances
        tips = [4, 8, 12, 16, 20]
        for i in range(len(tips) - 1):
            features.append(np.linalg.norm(landmarks[tips[i]] - landmarks[tips[i+1]]))
        
        # Thumb-to-finger distances
        for tip_idx in [8, 12, 16, 20]:
            features.append(np.linalg.norm(landmarks[4] - landmarks[tip_idx]))
        
        # Finger angles
        angle_joints = [(5,6,8), (9,10,12), (13,14,16), (17,18,20)]
        for a, b, c in angle_joints:
            ba = landmarks[a] - landmarks[b]
            bc = landmarks[c] - landmarks[b]
            cos = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-7)
            features.append(np.arccos(np.clip(cos, -1, 1)))
        
        # Palm dimensions
        pw = np.linalg.norm(landmarks[5] - landmarks[17])
        ph = np.linalg.norm(landmarks[0] - landmarks[9])
        features.extend([pw, ph, pw / (ph + 1e-7)])
        
        # Hand openness
        palm_center = (landmarks[0] + landmarks[9]) / 2
        tip_dists = [np.linalg.norm(landmarks[i] - palm_center) for i in tips]
        features.extend([np.mean(tip_dists), np.std(tip_dists)])
        
        # Finger states
        # Thumb
        if landmarks[5][0] > landmarks[0][0]:
            features.append(1.0 if landmarks[4][0] > landmarks[3][0] else 0.0)
        else:
            features.append(1.0 if landmarks[4][0] < landmarks[3][0] else 0.0)
        
        for tip, pip in zip([8,12,16,20], [6,10,14,18]):
            features.append(1.0 if landmarks[tip][1] < landmarks[pip][1] else 0.0)
        
        features.append(sum(features[-5:]))
        
        return np.array(features, dtype=np.float32)
    
    def run(self):
        """Main collection loop."""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        if not cap.isOpened():
            print("❌ Cannot open camera!")
            return
        
        print("=" * 60)
        print("🤟 Vision Sign – Data Collection Tool")
        print("=" * 60)
        print("Controls:")
        print("  Letter keys (A-Z)  → Set alphabet label")
        print("  Number keys (1-9)  → Set word label")
        print("  SPACE              → Start/Stop recording")
        print("  C                  → Clear current label data")
        print("  S                  → Save all collected data")
        print("  Q                  → Quit")
        print("=" * 60)
        
        fps_time = time.time()
        fps = 0
        frame_counter = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)
            
            # Draw UI overlay
            h, w = frame.shape[:2]
            
            # Status bar background
            cv2.rectangle(frame, (0, 0), (w, 80), (20, 20, 40), -1)
            cv2.rectangle(frame, (0, h-60), (w, h), (20, 20, 40), -1)
            
            # Current label
            label_color = (0, 255, 100) if self.recording else (100, 180, 255)
            cv2.putText(frame, f"Label: {self.current_label}", (15, 35),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, label_color, 2)
            
            # Recording indicator
            if self.recording:
                cv2.circle(frame, (w - 30, 35), 12, (0, 0, 255), -1)
                cv2.putText(frame, "REC", (w - 80, 42),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # Stats
            label_count = len(self.collected_data.get(self.current_label, []))
            cv2.putText(frame, f"Samples: {label_count}", (15, 65),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
            cv2.putText(frame, f"Total: {self.total_samples}", (220, 65),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
            cv2.putText(frame, f"FPS: {fps}", (420, 65),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
            
            # Instructions
            cv2.putText(frame, "SPACE: Record | S: Save | Q: Quit",
                       (15, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
            
            # Process hand landmarks
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Draw landmarks
                    self.mp_draw.draw_landmarks(
                        frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                        self.mp_styles.get_default_hand_landmarks_style(),
                        self.mp_styles.get_default_hand_connections_style()
                    )
                    
                    # Collect data if recording
                    if self.recording:
                        features = self.extract_features(hand_landmarks.landmark)
                        
                        if self.current_label not in self.collected_data:
                            self.collected_data[self.current_label] = []
                        
                        self.collected_data[self.current_label].append(features)
                        self.total_samples += 1
                        
                        # Visual feedback
                        cv2.rectangle(frame, (0, 80), (w, 85), (0, 255, 100), -1)
            else:
                if self.recording:
                    cv2.putText(frame, "No hand detected!", (w//2 - 120, h//2),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            # Show collected labels summary (right side)
            y_pos = 110
            for label in sorted(self.collected_data.keys()):
                count = len(self.collected_data[label])
                color = (0, 255, 100) if count >= 50 else (0, 200, 255) if count >= 20 else (100, 100, 255)
                cv2.putText(frame, f"{label}: {count}", (w - 120, y_pos),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
                y_pos += 18
            
            cv2.imshow('Vision Sign - Data Collector', frame)
            
            # FPS calculation
            frame_counter += 1
            if time.time() - fps_time >= 1.0:
                fps = frame_counter
                frame_counter = 0
                fps_time = time.time()
            
            # Key handling
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q') or key == 27:
                break
            elif key == ord(' '):
                self.recording = not self.recording
                status = "RECORDING" if self.recording else "PAUSED"
                print(f"  {'🔴' if self.recording else '⏸️ '} {status} - Label: {self.current_label}")
            elif key == ord('s'):
                self.save_data()
            elif key == ord('c'):
                if self.current_label in self.collected_data:
                    removed = len(self.collected_data[self.current_label])
                    self.total_samples -= removed
                    del self.collected_data[self.current_label]
                    print(f"  🗑️  Cleared {removed} samples for '{self.current_label}'")
            elif chr(key).upper() in self.alphabet_labels if key < 128 else False:
                self.current_label = chr(key).upper()
                self.recording = False
                print(f"  📝 Label: {self.current_label}")
            elif key in range(ord('1'), ord('1') + len(self.word_labels)):
                idx = key - ord('1')
                if idx < len(self.word_labels):
                    self.current_label = self.word_labels[idx]
                    self.recording = False
                    print(f"  📝 Label: {self.current_label}")
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Auto-save on exit
        if self.total_samples > 0:
            self.save_data()
    
    def save_data(self):
        """Save collected data to files."""
        if not self.collected_data:
            print("  ⚠️  No data to save!")
            return
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save as NPY
        all_features = []
        all_labels = []
        
        for label, features_list in self.collected_data.items():
            for features in features_list:
                all_features.append(features)
                all_labels.append(label)
        
        X = np.array(all_features, dtype=np.float32)
        
        # Create label mapping
        unique_labels = sorted(set(all_labels), key=lambda x: (len(x) > 1, x))
        label_to_idx = {l: i for i, l in enumerate(unique_labels)}
        y = np.array([label_to_idx[l] for l in all_labels], dtype=np.int32)
        
        # Save
        np.save(os.path.join(self.output_dir, f'X_collected_{timestamp}.npy'), X)
        np.save(os.path.join(self.output_dir, f'y_collected_{timestamp}.npy'), y)
        
        # Also save to main dataset directory for training
        dataset_dir = os.path.join(os.path.dirname(__file__), 'dataset')
        os.makedirs(dataset_dir, exist_ok=True)
        
        # Append or create
        x_path = os.path.join(dataset_dir, 'X_features.npy')
        y_path = os.path.join(dataset_dir, 'y_labels.npy')
        
        if os.path.exists(x_path):
            existing_X = np.load(x_path)
            existing_y = np.load(y_path)
            
            # Load existing label map
            with open(os.path.join(dataset_dir, 'label_map.json'), 'r') as f:
                existing_map = json.load(f)
            
            # Re-encode with existing mapping
            label_to_idx = existing_map['label_to_idx']
            for l in unique_labels:
                if l not in label_to_idx:
                    label_to_idx[l] = len(label_to_idx)
            
            y_reencoded = np.array([label_to_idx[l] for l in all_labels], dtype=np.int32)
            
            X = np.concatenate([existing_X, X], axis=0)
            y = np.concatenate([existing_y, y_reencoded], axis=0)
        
        np.save(x_path, X)
        np.save(y_path, y)
        
        # Update label map
        label_map = {
            'label_to_idx': label_to_idx,
            'idx_to_label': {str(v): k for k, v in label_to_idx.items()},
            'num_classes': len(label_to_idx),
            'num_features': X.shape[1],
            'labels': sorted(label_to_idx.keys(), key=lambda x: label_to_idx[x]),
        }
        
        with open(os.path.join(dataset_dir, 'label_map.json'), 'w') as f:
            json.dump(label_map, f, indent=2)
        
        # Summary
        print(f"\n  💾 Data saved!")
        print(f"     Total: {len(all_features)} samples across {len(unique_labels)} labels")
        for label in unique_labels:
            count = len(self.collected_data.get(label, []))
            print(f"       {label}: {count} samples")


if __name__ == '__main__':
    collector = DataCollector(output_dir='collected_data')
    collector.run()
