
import os
import argparse
from tensorflow.keras.preprocessing.image import ImageDataGenerator  # type: ignore
from tensorflow.keras.models import Sequential  # type: ignore
from tensorflow.keras.layers import Conv2D, MaxPooling2D, BatchNormalization  # type: ignore
from tensorflow.keras.layers import Dropout, Dense, Activation, GlobalAveragePooling2D  # type: ignore
from tensorflow.keras.optimizers import Adam  # type: ignore
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau  # type: ignore

# ==========================================
# 🔧 Configuration
# ==========================================
IMG_SIZE = (48, 48)
BATCH_SIZE = 64
EPOCHS = 50
NUM_CLASSES = 7
EMOTIONS = ['angry', 'disgust', 'fear', 'happy', 'neutral', 'sad', 'surprise']

def build_model(input_shape=(48, 48, 1), num_classes=7):
    """
    Builds a lightweight CNN model inspired by Mini-Xception.
    Optimized for real-time inference on CPU.
    """
    model = Sequential()

    # block 1
    model.add(Conv2D(64, (3, 3), padding='same', input_shape=input_shape))
    model.add(BatchNormalization())
    model.add(Activation('relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.25))

    # block 2
    model.add(Conv2D(128, (5, 5), padding='same'))
    model.add(BatchNormalization())
    model.add(Activation('relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.25))

    # block 3
    model.add(Conv2D(512, (3, 3), padding='same'))
    model.add(BatchNormalization())
    model.add(Activation('relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.25))

    # block 4
    model.add(Conv2D(512, (3, 3), padding='same'))
    model.add(BatchNormalization())
    model.add(Activation('relu'))
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.25))

    # Head
    model.add(GlobalAveragePooling2D())
    model.add(Dense(512))
    model.add(BatchNormalization())
    model.add(Activation('relu'))
    model.add(Dropout(0.5))
    model.add(Dense(num_classes, activation='softmax'))

    return model

def main(data_dir, output_model, epochs=EPOCHS, batch_size=BATCH_SIZE):
    # 1. Data Generators (Augmentation & Preprocessing)
    print(f"Loading data from: {data_dir}")
    
    train_datagen = ImageDataGenerator(
        rescale=1./255,
        rotation_range=15,
        zoom_range=0.15,
        width_shift_range=0.1,
        height_shift_range=0.1,
        horizontal_flip=True,
        validation_split=0.2  # auto-split if only one folder provided, else expect train/val folders
    )

    # Check if separate train/val folders exist
    train_dir = os.path.join(data_dir, 'train')
    val_dir = os.path.join(data_dir, 'test') # Common convention: train / test (or val)

    if os.path.exists(train_dir) and os.path.exists(val_dir):
        print("Found 'train' and 'test' directories.")
        train_generator = train_datagen.flow_from_directory(
            train_dir,
            target_size=IMG_SIZE,
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            shuffle=True
        )

        val_datagen = ImageDataGenerator(rescale=1./255)
        validation_generator = val_datagen.flow_from_directory(
            val_dir,
            target_size=IMG_SIZE,
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            shuffle=False
        )
    else:
        print("Using single directory with validation split.")
        train_generator = train_datagen.flow_from_directory(
            data_dir,
            target_size=IMG_SIZE,
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            subset='training',
            shuffle=True
        )
        
        validation_generator = train_datagen.flow_from_directory(
            data_dir,
            target_size=IMG_SIZE,
            color_mode='grayscale',
            batch_size=batch_size,
            class_mode='categorical',
            subset='validation',
            shuffle=False
        )

    # 2. Build Model
    print("Building Model...")
    model = build_model(num_classes=train_generator.num_classes)
    
    opt = Adam(learning_rate=0.001)
    model.compile(optimizer=opt, loss='categorical_crossentropy', metrics=['accuracy'])
    model.summary()

    # 3. Callbacks
    checkpoint = ModelCheckpoint(
        output_model,
        monitor='val_accuracy',
        save_best_only=True,
        mode='max',
        verbose=1
    )
    
    early_stop = EarlyStopping(
        monitor='val_loss',
        patience=10,
        verbose=1,
        restore_best_weights=True
    )
    
    reduce_lr = ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.2,
        patience=3,
        min_lr=0.00001,
        verbose=1
    )

    callbacks_list = [checkpoint, early_stop, reduce_lr]

    # 4. Train
    print("Starting Training...")
    _history = model.fit(
        train_generator,
        steps_per_epoch=train_generator.samples // batch_size,
        epochs=epochs,
        validation_data=validation_generator,
        validation_steps=validation_generator.samples // batch_size,
        callbacks=callbacks_list
    )

    print("Training Complete.")
    print(f"Model saved to {output_model}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Emotion Detection Model")
    parser.add_argument("--data", type=str, required=True, help="Path to dataset directory (containing class folders or train/test subfolders)")
    parser.add_argument("--output", type=str, default="custom_emotion_model.keras", help="Path to save the trained model")
    parser.add_argument("--epochs", type=int, default=50, help="Number of epochs")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.data):
        print(f"Error: Data directory '{args.data}' not found.")
    else:
        main(args.data, args.output, args.epochs)
