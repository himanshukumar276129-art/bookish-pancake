"""
Vision Sign – ISL Sign Language Model Training
================================================
Trains a deep neural network for ISL sign language recognition
using MediaPipe hand landmark features.

Architecture: Multi-layer classifier with:
- Batch Normalization for training stability
- Dropout for regularization
- Skip connections for better gradient flow
- Learning rate scheduling

Model: TensorFlow/Keras Sequential + Custom ResBlock
Output: Saved model in SavedModel, H5, and TFLite formats
"""

import os
import sys
import json
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Set TF logging level before import
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'


def check_dependencies():
    """Check and install required packages."""
    required = ['tensorflow', 'scikit-learn', 'matplotlib']
    missing = []
    
    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
        except ImportError:
            missing.append(pkg)
    
    if missing:
        print(f"📦 Installing missing packages: {', '.join(missing)}")
        import subprocess
        for pkg in missing:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', pkg, '-q'])
        print("✅ Packages installed!\n")


def train_model(
    dataset_dir='dataset',
    model_dir='trained_model',
    epochs=150,
    batch_size=32,
    learning_rate=0.001,
    validation_split=0.2,
    test_split=0.1,
):
    """Train the ISL sign language recognition model."""
    
    check_dependencies()
    
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers, callbacks, regularizers
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import classification_report, confusion_matrix
    
    print("=" * 70)
    print("🧠 Vision Sign – ISL Model Training Pipeline")
    print("=" * 70)
    print(f"TensorFlow version: {tf.__version__}")
    print(f"GPU available: {len(tf.config.list_physical_devices('GPU')) > 0}")
    print()
    
    # ================================================================
    # 1. Load Dataset
    # ================================================================
    print("📂 Loading dataset...")
    
    X = np.load(os.path.join(dataset_dir, 'X_features.npy'))
    y = np.load(os.path.join(dataset_dir, 'y_labels.npy'))
    
    with open(os.path.join(dataset_dir, 'label_map.json'), 'r') as f:
        label_map = json.load(f)
    
    num_classes = label_map['num_classes']
    num_features = X.shape[1]
    labels = label_map['labels']
    
    print(f"   Samples: {X.shape[0]}")
    print(f"   Features: {num_features}")
    print(f"   Classes: {num_classes}")
    print(f"   Labels: {labels[:10]}... (showing first 10)")
    print()
    
    # ================================================================
    # 2. Preprocessing
    # ================================================================
    print("⚙️  Preprocessing...")
    
    # Handle NaN/Inf
    X = np.nan_to_num(X, nan=0.0, posinf=1.0, neginf=0.0)
    
    # Standardize features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Save scaler parameters
    os.makedirs(model_dir, exist_ok=True)
    scaler_params = {
        'mean': scaler.mean_.tolist(),
        'scale': scaler.scale_.tolist(),
        'var': scaler.var_.tolist(),
    }
    with open(os.path.join(model_dir, 'scaler_params.json'), 'w') as f:
        json.dump(scaler_params, f)
    
    # Split dataset
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X_scaled, y, test_size=test_split, random_state=42, stratify=y
    )
    
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=validation_split, random_state=42, stratify=y_train_val
    )
    
    print(f"   Train: {X_train.shape[0]} samples")
    print(f"   Val:   {X_val.shape[0]} samples")
    print(f"   Test:  {X_test.shape[0]} samples")
    print()
    
    # One-hot encode labels
    y_train_oh = keras.utils.to_categorical(y_train, num_classes)
    y_val_oh = keras.utils.to_categorical(y_val, num_classes)
    y_test_oh = keras.utils.to_categorical(y_test, num_classes)
    
    # ================================================================
    # 3. Build Model
    # ================================================================
    print("🏗️  Building model architecture...")
    
    # Input
    inputs = keras.Input(shape=(num_features,), name='landmark_features')
    
    # Block 1
    x = layers.Dense(512, kernel_regularizer=regularizers.l2(1e-4))(inputs)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    x = layers.Dropout(0.3)(x)
    
    # Block 2
    x = layers.Dense(256, kernel_regularizer=regularizers.l2(1e-4))(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    x = layers.Dropout(0.3)(x)
    
    # Block 3 with residual connection
    residual = layers.Dense(256)(x)  # project for skip connection
    x = layers.Dense(256, kernel_regularizer=regularizers.l2(1e-4))(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    x = layers.Dropout(0.25)(x)
    x = layers.Dense(256, kernel_regularizer=regularizers.l2(1e-4))(x)
    x = layers.BatchNormalization()(x)
    x = layers.Add()([x, residual])  # skip connection
    x = layers.Activation('relu')(x)
    
    # Block 4
    x = layers.Dense(128, kernel_regularizer=regularizers.l2(1e-4))(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    x = layers.Dropout(0.2)(x)
    
    # Block 5
    x = layers.Dense(64)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation('relu')(x)
    
    # Output
    outputs = layers.Dense(num_classes, activation='softmax', name='predictions')(x)
    
    model = keras.Model(inputs=inputs, outputs=outputs, name='VisionSign_ISL_v1')
    
    # Compile
    optimizer = keras.optimizers.Adam(learning_rate=learning_rate)
    
    model.compile(
        optimizer=optimizer,
        loss='categorical_crossentropy',
        metrics=['accuracy', keras.metrics.TopKCategoricalAccuracy(k=3, name='top3_acc')]
    )
    
    model.summary()
    print()
    
    # ================================================================
    # 4. Callbacks
    # ================================================================
    cb = [
        callbacks.EarlyStopping(
            monitor='val_accuracy',
            patience=25,
            restore_best_weights=True,
            verbose=1
        ),
        callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=10,
            min_lr=1e-6,
            verbose=1
        ),
        callbacks.ModelCheckpoint(
            filepath=os.path.join(model_dir, 'best_model.keras'),
            monitor='val_accuracy',
            save_best_only=True,
            verbose=1
        ),
    ]
    
    # ================================================================
    # 5. Train
    # ================================================================
    print("🚀 Starting training...\n")
    
    history = model.fit(
        X_train, y_train_oh,
        validation_data=(X_val, y_val_oh),
        epochs=epochs,
        batch_size=batch_size,
        callbacks=cb,
        verbose=1
    )
    
    # ================================================================
    # 6. Evaluate
    # ================================================================
    print("\n" + "=" * 70)
    print("📊 Evaluation Results")
    print("=" * 70)
    
    # Test set evaluation
    test_loss, test_acc, test_top3 = model.evaluate(X_test, y_test_oh, verbose=0)
    print(f"\n🎯 Test Accuracy:  {test_acc * 100:.2f}%")
    print(f"🎯 Top-3 Accuracy: {test_top3 * 100:.2f}%")
    print(f"📉 Test Loss:      {test_loss:.4f}")
    
    # Per-class classification report
    y_pred = model.predict(X_test, verbose=0)
    y_pred_classes = np.argmax(y_pred, axis=1)
    
    idx_to_label = label_map['idx_to_label']
    target_names = [idx_to_label[str(i)] for i in range(num_classes)]
    
    print("\n📋 Classification Report:")
    print("-" * 70)
    report = classification_report(y_test, y_pred_classes, target_names=target_names)
    print(report)
    
    # Save classification report
    report_dict = classification_report(y_test, y_pred_classes, target_names=target_names, output_dict=True)
    with open(os.path.join(model_dir, 'classification_report.json'), 'w') as f:
        json.dump(report_dict, f, indent=2)
    
    # ================================================================
    # 7. Save Model (Multiple Formats)
    # ================================================================
    print("\n💾 Saving model...")
    
    # Keras format
    model.save(os.path.join(model_dir, 'isl_model.keras'))
    print(f"   ✅ Keras:     {model_dir}/isl_model.keras")
    
    # H5 format
    model.save(os.path.join(model_dir, 'isl_model.h5'))
    print(f"   ✅ H5:        {model_dir}/isl_model.h5")
    
    # SavedModel format
    saved_model_path = os.path.join(model_dir, 'saved_model')
    model.save(saved_model_path)
    print(f"   ✅ SavedModel: {saved_model_path}/")
    
    # TFLite format (for mobile/edge deployment)
    try:
        converter = tf.lite.TFLiteConverter.from_keras_model(model)
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        tflite_model = converter.convert()
        
        tflite_path = os.path.join(model_dir, 'isl_model.tflite')
        with open(tflite_path, 'wb') as f:
            f.write(tflite_model)
        print(f"   ✅ TFLite:    {tflite_path} ({len(tflite_model) / 1024:.1f} KB)")
    except Exception as e:
        print(f"   ⚠️ TFLite conversion failed: {e}")
    
    # Save training history
    history_data = {k: [float(v) for v in vals] for k, vals in history.history.items()}
    with open(os.path.join(model_dir, 'training_history.json'), 'w') as f:
        json.dump(history_data, f, indent=2)
    
    # Save model metadata
    metadata = {
        'model_name': 'VisionSign_ISL_v1',
        'num_classes': num_classes,
        'num_features': num_features,
        'labels': labels,
        'test_accuracy': float(test_acc),
        'test_top3_accuracy': float(test_top3),
        'test_loss': float(test_loss),
        'total_params': int(model.count_params()),
        'epochs_trained': len(history.history['loss']),
        'best_val_accuracy': float(max(history.history['val_accuracy'])),
        'architecture': 'Dense-512 → BN → Dense-256 → BN → ResBlock-256 → Dense-128 → Dense-64 → Softmax',
    }
    with open(os.path.join(model_dir, 'model_metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # ================================================================
    # 8. Generate Training Plots
    # ================================================================
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        
        # Accuracy plot
        axes[0].plot(history.history['accuracy'], label='Train', linewidth=2)
        axes[0].plot(history.history['val_accuracy'], label='Validation', linewidth=2)
        axes[0].set_title('Model Accuracy', fontsize=14, fontweight='bold')
        axes[0].set_xlabel('Epoch')
        axes[0].set_ylabel('Accuracy')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Loss plot
        axes[1].plot(history.history['loss'], label='Train', linewidth=2)
        axes[1].plot(history.history['val_loss'], label='Validation', linewidth=2)
        axes[1].set_title('Model Loss', fontsize=14, fontweight='bold')
        axes[1].set_xlabel('Epoch')
        axes[1].set_ylabel('Loss')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        # Learning rate plot (if available)
        if 'lr' in history.history:
            axes[2].plot(history.history['lr'], linewidth=2, color='green')
            axes[2].set_title('Learning Rate', fontsize=14, fontweight='bold')
            axes[2].set_xlabel('Epoch')
            axes[2].set_ylabel('LR')
            axes[2].set_yscale('log')
            axes[2].grid(True, alpha=0.3)
        else:
            # Top-3 accuracy
            axes[2].plot(history.history['top3_acc'], label='Train', linewidth=2)
            axes[2].plot(history.history['val_top3_acc'], label='Validation', linewidth=2)
            axes[2].set_title('Top-3 Accuracy', fontsize=14, fontweight='bold')
            axes[2].set_xlabel('Epoch')
            axes[2].set_ylabel('Top-3 Accuracy')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plot_path = os.path.join(model_dir, 'training_plots.png')
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Plots:     {plot_path}")
        
    except Exception as e:
        print(f"   ⚠️ Plot generation failed: {e}")
    
    # ================================================================
    # 9. Summary
    # ================================================================
    print("\n" + "=" * 70)
    print("🎉 Training Complete!")
    print("=" * 70)
    print(f"   Model:           VisionSign_ISL_v1")
    print(f"   Classes:          {num_classes}")
    print(f"   Parameters:       {model.count_params():,}")
    print(f"   Test Accuracy:    {test_acc * 100:.2f}%")
    print(f"   Top-3 Accuracy:   {test_top3 * 100:.2f}%")
    print(f"   Epochs Trained:   {len(history.history['loss'])}")
    print(f"   Best Val Acc:     {max(history.history['val_accuracy']) * 100:.2f}%")
    print(f"   Model saved to:   {os.path.abspath(model_dir)}/")
    print("=" * 70)
    
    return model, history


if __name__ == '__main__':
    # First, generate dataset if it doesn't exist
    if not os.path.exists('dataset/X_features.npy'):
        print("📊 Dataset not found. Generating synthetic dataset first...\n")
        from generate_dataset import generate_full_dataset
        generate_full_dataset(output_dir='dataset', samples_per_class=150)
        print()
    
    # Train the model
    model, history = train_model(
        dataset_dir='dataset',
        model_dir='trained_model',
        epochs=150,
        batch_size=32,
        learning_rate=0.001,
    )
