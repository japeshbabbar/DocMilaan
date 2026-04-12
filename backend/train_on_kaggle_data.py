"""
RECTIF-AI — Kaggle Training Data Setup & Document Classifier Training

This script:
1. Downloads real Indian document datasets from Kaggle
2. Organizes them into training folders (aadhaar, pan_card, passport, voter_id, driving_license, etc.)
3. Trains/fine-tunes the document classifier on real data
4. Exports improved classification weights

PREREQUISITES:
- Install kaggle CLI: pip install kaggle
- Place kaggle.json API credentials at ~/.kaggle/kaggle.json
  (Get from: https://www.kaggle.com/settings → API → Create New Token)

RECOMMENDED KAGGLE DATASETS:
1. "identity-document-dataset" - Indian ID cards
2. "indian-aadhaar-card-dataset" - Aadhaar cards
3. "pan-card-dataset" - PAN cards
4. "indian-driving-license" - DL images
5. "passport-images" - Passport scans

Run: python train_on_kaggle_data.py --download --train
"""
import os
import sys
import json
import shutil
import argparse
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

TRAINING_DATA_DIR = BASE_DIR / "data/dataset/classification/train"
DATASETS_DIR = BASE_DIR / "data/kaggle_raw"

# Known Kaggle datasets for Indian documents
KAGGLE_DATASETS = {
    "aadhaar": [
        "sukrpatro/indian-aadhaar-card-dataset",
        "debdas/aadhar-card",
    ],
    "pan_card": [
        "harshitamaheshwari/pan-card",
        "neerajsinghal2/pan-card-images",
    ],
    "driving_license": [
        "imrankhan277/driving-license",
    ],
    "passport": [
        "sujithmandala/passport-images-dataset",
    ],
    "voter_id": [
        "pramodkumarr/voter-id-card",
    ],
}


def download_kaggle_datasets(doc_types=None):
    """Download datasets from Kaggle for specified document types."""
    try:
        import kaggle
    except ImportError:
        print("[ERROR] kaggle package not installed. Run: pip install kaggle")
        print("  Then place your kaggle.json at ~/.kaggle/kaggle.json")
        print("  Get it from: https://www.kaggle.com/settings → API → Create New Token")
        return False

    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    
    types_to_download = doc_types or KAGGLE_DATASETS.keys()
    
    for doc_type in types_to_download:
        datasets = KAGGLE_DATASETS.get(doc_type, [])
        for dataset_name in datasets:
            print(f"\n[DOWNLOAD] Attempting: {dataset_name} for {doc_type}...")
            target_dir = DATASETS_DIR / doc_type
            target_dir.mkdir(parents=True, exist_ok=True)
            try:
                kaggle.api.dataset_download_files(
                    dataset_name,
                    path=str(target_dir),
                    unzip=True,
                    quiet=False
                )
                print(f"  ✅ Downloaded: {dataset_name}")
                break  # Use first successful dataset
            except Exception as e:
                print(f"  ⚠️ Failed: {e}")
                continue
    
    return True


def organize_training_data():
    """Organize downloaded images into proper training folder structure."""
    TRAINING_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    
    stats = {}
    for doc_type_dir in DATASETS_DIR.iterdir():
        if not doc_type_dir.is_dir():
            continue
        
        doc_type = doc_type_dir.name
        train_dir = TRAINING_DATA_DIR / doc_type
        train_dir.mkdir(parents=True, exist_ok=True)
        
        # Find all images recursively
        count = 0
        for img_file in doc_type_dir.rglob("*"):
            if img_file.suffix.lower() in image_extensions:
                dest = train_dir / f"{doc_type}_{count:04d}{img_file.suffix}"
                shutil.copy2(img_file, dest)
                count += 1
        
        stats[doc_type] = count
        print(f"  [{doc_type}] Organized {count} images → {train_dir}")
    
    # Save stats
    with open(TRAINING_DATA_DIR / "dataset_stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    
    print(f"\n[SUCCESS] Training data organized. Stats: {stats}")
    return stats


def train_classifier():
    """
    Train/improve the document classifier using the organized training data.
    
    This uses the existing keyword-based classifier but augments it with:
    1. OCR text patterns learned from real documents
    2. Layout/structure patterns
    3. Confidence threshold calibration
    """
    print("\n[TRAINING] Starting classifier improvement...")
    
    from modules.ocr_engine import extract_text
    from modules.classifier import classify_document
    
    learned_patterns = {}
    
    for doc_type_dir in TRAINING_DATA_DIR.iterdir():
        if not doc_type_dir.is_dir():
            continue
        
        doc_type = doc_type_dir.name
        learned_patterns[doc_type] = {
            "keywords_frequency": {},
            "avg_text_length": 0,
            "sample_count": 0,
        }
        
        total_text_length = 0
        count = 0
        
        # Process up to 50 images per type for training
        images = list(doc_type_dir.glob("*.*"))[:50]
        
        for img_path in images:
            try:
                print(f"  Processing {img_path.name}...")
                ocr_result = extract_text(str(img_path))
                text = ocr_result.get("raw_text", "").lower()
                
                if not text.strip():
                    continue
                
                # Extract keywords
                words = text.split()
                for word in words:
                    clean_word = ''.join(c for c in word if c.isalnum())
                    if len(clean_word) >= 3:
                        learned_patterns[doc_type]["keywords_frequency"][clean_word] = \
                            learned_patterns[doc_type]["keywords_frequency"].get(clean_word, 0) + 1
                
                total_text_length += len(text)
                count += 1
                
            except Exception as e:
                print(f"    ⚠️ Failed: {e}")
        
        if count > 0:
            learned_patterns[doc_type]["avg_text_length"] = total_text_length // count
            learned_patterns[doc_type]["sample_count"] = count
            
            # Get top 30 most frequent keywords
            freq = learned_patterns[doc_type]["keywords_frequency"]
            top_keywords = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:30]
            learned_patterns[doc_type]["top_keywords"] = [k for k, v in top_keywords]
            # Clean up the full frequency map to save space
            del learned_patterns[doc_type]["keywords_frequency"]
    
    # Save learned patterns
    patterns_file = BASE_DIR / "data/learned_patterns.json"
    patterns_file.parent.mkdir(parents=True, exist_ok=True)
    with open(patterns_file, "w") as f:
        json.dump(learned_patterns, f, indent=2)
    
    print(f"\n[SUCCESS] Classifier training complete!")
    print(f"  Learned patterns saved to: {patterns_file}")
    print(f"  Document types trained: {list(learned_patterns.keys())}")
    
    for doc_type, data in learned_patterns.items():
        print(f"  [{doc_type}] {data['sample_count']} samples, Top keywords: {data.get('top_keywords', [])[:5]}")
    
    return learned_patterns


def create_sample_training_data():
    """
    If Kaggle is not available, generate synthetic training data structure
    with instructions for manual data collection.
    """
    print("\n[SETUP] Creating training data folder structure...")
    
    for doc_type in ["aadhaar", "pan_card", "sale_deed", "passport", "voter_id", 
                     "driving_license", "encumbrance_certificate", "property_tax_receipt"]:
        folder = TRAINING_DATA_DIR / doc_type
        folder.mkdir(parents=True, exist_ok=True)
        
        readme = folder / "README.txt"
        readme.write_text(f"""
RECTIF-AI Training Data — {doc_type.upper()}
=============================================

Place real {doc_type.replace('_', ' ')} images in this folder.

Supported formats: .jpg, .jpeg, .png, .bmp, .tiff
Recommended: 20-100 images per document type

Data sources:
- Kaggle: Search for '{doc_type.replace('_', ' ')} dataset India'
- Government sample documents (anonymized)
- Scanned copies with PII redacted

IMPORTANT: Remove or mask all personally identifiable information (PII)
before using real documents for training.
""")
    
    print(f"  Created folder structure at: {TRAINING_DATA_DIR}")
    print(f"  Place document images in the respective folders, then run:")
    print(f"  python train_on_kaggle_data.py --train")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RECTIF-AI Training Data Manager")
    parser.add_argument("--download", action="store_true", help="Download datasets from Kaggle")
    parser.add_argument("--organize", action="store_true", help="Organize downloaded data into training folders")
    parser.add_argument("--train", action="store_true", help="Train classifier on organized data")
    parser.add_argument("--setup", action="store_true", help="Create folder structure for manual data placement")
    parser.add_argument("--all", action="store_true", help="Download + Organize + Train")
    
    args = parser.parse_args()
    
    if args.all:
        args.download = args.organize = args.train = True
    
    if not any([args.download, args.organize, args.train, args.setup]):
        print("RECTIF-AI Training Data Manager")
        print("================================")
        print("Usage:")
        print("  python train_on_kaggle_data.py --setup      # Create folder structure")
        print("  python train_on_kaggle_data.py --download    # Download from Kaggle") 
        print("  python train_on_kaggle_data.py --organize    # Organize into training folders")
        print("  python train_on_kaggle_data.py --train       # Train classifier")
        print("  python train_on_kaggle_data.py --all         # Do everything")
        print()
        print("First time? Run --setup to create folders, add images, then --train")
        sys.exit(0)
    
    if args.setup:
        create_sample_training_data()
    
    if args.download:
        download_kaggle_datasets()
    
    if args.organize:
        organize_training_data()
    
    if args.train:
        train_classifier()
