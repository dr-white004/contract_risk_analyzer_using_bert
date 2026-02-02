"""
Contract Clause Classification - Fine-tuning Script
This script fine-tunes DistilBERT for clause type classification
"""

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, f1_score
from transformers import (
    DistilBertTokenizer, 
    DistilBertForSequenceClassification,
    Trainer, 
    TrainingArguments
)
from datasets import Dataset
import torch
import json
import os

# ========== CONFIGURATION ==========
MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = "./models/clause-classifier"
DATA_PATH = "./data/clauses.csv"
MAX_LENGTH = 256
EPOCHS = 3
BATCH_SIZE = 16
LEARNING_RATE = 2e-5

# ========== STEP 1: LOAD DATA ==========
print("📂 Loading dataset...")
df = pd.read_csv(DATA_PATH, quotechar='"', escapechar='\\', on_bad_lines='warn')

# Check data quality
print(f"✅ Loaded {len(df)} clauses")
print(f"📊 Label distribution:\n{df['label'].value_counts()}")

# Verify no missing values
assert df.isnull().sum().sum() == 0, "❌ Dataset contains missing values!"

# ========== STEP 2: CREATE LABEL MAPPINGS ==========
# Clean labels and create mappings
df['label'] = df['label'].str.strip().str.replace(r"['\"]+$", "", regex=True)
labels = sorted(df['label'].unique().tolist())
label2id = {label: idx for idx, label in enumerate(labels)}
id2label = {idx: label for label, idx in label2id.items()}

print(f"🏷️  Labels: {labels}")

# Save label mappings
os.makedirs(OUTPUT_DIR, exist_ok=True)
with open(f"{OUTPUT_DIR}/label_mapping.json", "w") as f:
    json.dump({"label2id": label2id, "id2label": id2label}, f, indent=2)

# Add numeric labels
df['label_id'] = df['label'].map(label2id)

# ========== STEP 3: TRAIN/TEST SPLIT ==========
train_df, val_df = train_test_split(
    df, 
    test_size=0.2, 
    random_state=42,
    stratify=df['label']  # Ensures balanced split
)

print(f"📊 Train size: {len(train_df)} | Validation size: {len(val_df)}")

# Convert to Hugging Face Dataset
train_dataset = Dataset.from_pandas(train_df[['text', 'label_id']])
val_dataset = Dataset.from_pandas(val_df[['text', 'label_id']])

# ========== STEP 4: TOKENIZATION ==========
print("🔤 Tokenizing...")
tokenizer = DistilBertTokenizer.from_pretrained(MODEL_NAME)

def tokenize_function(examples):
    return tokenizer(
        examples['text'], 
        padding='max_length', 
        truncation=True,
        max_length=MAX_LENGTH
    )

train_dataset = train_dataset.map(tokenize_function, batched=True)
val_dataset = val_dataset.map(tokenize_function, batched=True)

# Set format for PyTorch
train_dataset = train_dataset.rename_column("label_id", "labels")
val_dataset = val_dataset.rename_column("label_id", "labels")

train_dataset.set_format('torch', columns=['input_ids', 'attention_mask', 'labels'])
val_dataset.set_format('torch', columns=['input_ids', 'attention_mask', 'labels'])

# ========== STEP 5: LOAD MODEL ==========
print("🤖 Loading DistilBERT...")
model = DistilBertForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=len(labels),
    id2label=id2label,
    label2id=label2id
)

# ========== STEP 6: TRAINING CONFIGURATION ==========
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    per_device_eval_batch_size=BATCH_SIZE,
    learning_rate=LEARNING_RATE,
    weight_decay=0.01,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    logging_dir=f"{OUTPUT_DIR}/logs",
    logging_steps=10,
    save_total_limit=2,  # Only keep 2 best checkpoints
)

# ========== STEP 7: DEFINE METRICS ==========
def compute_metrics(eval_pred):
    predictions, labels = eval_pred
    preds = predictions.argmax(-1)
    
    # Calculate F1 score (macro average)
    f1 = f1_score(labels, preds, average='macro')
    
    return {"f1": f1}

# ========== STEP 8: TRAIN THE MODEL ==========
print("🚀 Starting training...")
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
    compute_metrics=compute_metrics,
)

trainer.train()

# ========== STEP 9: EVALUATE ==========
print("📊 Evaluating model...")
results = trainer.evaluate()
print(f"✅ Validation F1 Score: {results['eval_f1']:.4f}")

# Generate classification report
predictions = trainer.predict(val_dataset)
preds = predictions.predictions.argmax(-1)
true_labels = predictions.label_ids

print("\n📋 Classification Report:")
print(classification_report(
    true_labels, 
    preds, 
    target_names=labels,
    digits=3
))

# ========== STEP 10: SAVE MODEL ==========
print("💾 Saving model...")
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)

print(f"✅ Model saved to {OUTPUT_DIR}")
print(f"📦 Model size: ~66MB")
print("\n🎉 Training complete! You can now use this model in FastAPI.")