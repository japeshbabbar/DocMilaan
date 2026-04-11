"""
RECTIF-AI — ML Dataset Pipeline Generator

Generates highly augmented, realistic Indian government document images,
calculating precise bounding boxes (for OCR training) and automatically 
structuring them into classification, extraction, and mismatch datasets.
"""
import os
import sys
import random
import json
from pathlib import Path
from datetime import datetime

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
except ImportError:
    print("Install Pillow: pip install Pillow")
    sys.exit(1)

# Base Dataset Directory Structure
DATASET_DIR = Path("data/dataset")
CLASS_DIR = DATASET_DIR / "classification" / "train"
EXTRACT_DIR = DATASET_DIR / "extraction"
MISMATCH_DIR = DATASET_DIR / "mismatch_detection"
FRAUD_DIR = DATASET_DIR / "fraud_tampering"

# ─── Data Generation Utilities ───────────────────────────────
FIRST_NAMES_MALE = ["Rajesh", "Suresh", "Amit", "Rahul", "Vikram", "Deepak", "Sanjay", "Arun"]
FIRST_NAMES_FEMALE = ["Priya", "Sunita", "Anita", "Kavita", "Neha", "Rani", "Meena", "Sonia"]
LAST_NAMES = ["Kumar", "Singh", "Sharma", "Verma", "Gupta", "Jain", "Agarwal", "Patel"]
FATHER_NAMES = ["Ram Prasad", "Shyam Lal", "Mohan Das", "Hari Om", "Brij Mohan"]
DELHI_AREAS = ["Dwarka Sector 21, New Delhi - 110077", "Rohini Sector 24, Delhi - 110085"]

def _random_name(gender="M"):
    first = random.choice(FIRST_NAMES_MALE if gender == "M" else FIRST_NAMES_FEMALE)
    last = random.choice(LAST_NAMES)
    return f"{first} {last}"

def _random_dob(min_age=21, max_age=60):
    age = random.randint(min_age, max_age)
    year = datetime.now().year - age
    return f"{random.randint(1, 28):02d}/{random.randint(1, 12):02d}/{year}"

def _get_font(size=16):
    font_paths = ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"]
    for fp in font_paths:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()

def _augment_image(img):
    """Applying severe data augmentation to mimic poor mobile scans."""
    # 1. Random Brightness/Contrast
    if random.random() > 0.5:
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(random.uniform(0.6, 1.3))
    if random.random() > 0.5:
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(random.uniform(0.7, 1.2))
    
    # 2. Gaussian Blur (simulating out of focus)
    if random.random() > 0.3:
        img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.5, 1.5)))
        
    return img

def draw_text_with_bbox(draw, xy, text, fill, font, fields_list, label_name=None):
    """Draw text and optionally register its bounding box for OCR training."""
    draw.text(xy, text, fill=fill, font=font)
    if label_name and hasattr(font, 'getbbox'):
        # For Pillow > 9.2.0
        bbox = draw.textbbox(xy, text, font=font) 
        fields_list.append({
            "label": label_name,
            "text": text,
            "box": [bbox[0], bbox[1], bbox[2], bbox[3]]
        })

# ─── Generators ───────────────────────────────
def generate_aadhaar(output_path, idx, name_override=None, dob_override=None):
    gender = random.choice(["M", "F"])
    name = name_override or _random_name(gender)
    dob = dob_override or _random_dob()
    aadhaar = f"{random.randint(2000,9999)} {random.randint(1000,9999)} {random.randint(1000,9999)}"
    
    img = Image.new("RGB", (850, 540), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 850, 8], fill="#FF9933")
    draw.rectangle([0, 532, 850, 540], fill="#138808")

    font_large = _get_font(18)
    font_normal = _get_font(14)
    font_aadhaar = _get_font(28)

    draw.text((280, 20), "Government of India", fill="#000", font=font_normal)
    draw.rectangle([30, 130, 200, 330], outline="#CCC", width=2)
    
    bboxes = []
    y = 130
    draw_text_with_bbox(draw, (220, y), name, "#000", font_large, bboxes, "name"); y += 55
    draw_text_with_bbox(draw, (220, y), f"DOB: {dob}", "#555", font_normal, bboxes, "dob"); y += 88
    draw_text_with_bbox(draw, (220, y), aadhaar, "#000", font_aadhaar, bboxes, "aadhaar_number")
    
    img = _augment_image(img)
    img.save(output_path)
    return {"fields": {"name": name, "dob": dob, "aadhaar": aadhaar}, "bboxes": bboxes}


def generate_pan(output_path, idx, name_override=None, dob_override=None):
    gender = random.choice(["M", "F"])
    name = name_override or _random_name(gender)
    dob = dob_override or _random_dob()
    pan = f"ABCDE{random.randint(1000,9999)}F"
    
    img = Image.new("RGB", (850, 540), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 850, 70], fill="#003366")
    draw.text((80, 10), "INCOME TAX DEPARTMENT", fill="#FFF", font=_get_font(20))
    
    font_large = _get_font(16)
    font_pan = _get_font(28)

    bboxes = []
    y = 163
    draw_text_with_bbox(draw, (40, y), name.upper(), "#000", font_large, bboxes, "name"); y += 88
    draw_text_with_bbox(draw, (40, y), dob, "#000", font_large, bboxes, "dob"); y += 63
    draw_text_with_bbox(draw, (40, y), pan, "#000", font_pan, bboxes, "pan_number")
    
    img = _augment_image(img)
    img.save(output_path)
    return {"fields": {"name": name, "dob": dob, "pan": pan}, "bboxes": bboxes}


# ─── Pipelines ───────────────────────────────
def execute_pipeline(count_per_type=20):
    CLASS_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    MISMATCH_DIR.mkdir(parents=True, exist_ok=True)
    
    generators = {
        "aadhaar": generate_aadhaar,
        "pan_card": generate_pan
    }

    annotations = {"images": {}}
    
    # 1. Classification & Extraction Dataset
    print("\n[PHASE 1] Building Classification & Extraction Datasets...")
    for doc_type, gen_func in generators.items():
        out_dir = CLASS_DIR / doc_type
        out_dir.mkdir(parents=True, exist_ok=True)
        
        for i in range(count_per_type):
            filename = f"{doc_type}_{i:04d}.png"
            path = out_dir / filename
            result = gen_func(str(path), i)
            
            annotations["images"][filename] = {
                "class": doc_type,
                "bboxes": result["bboxes"]
            }
        print(f"  [OK] Simulated & Augmented {count_per_type} {doc_type}s")

    # Save Extraction Bounding Boxes globally
    with open(EXTRACT_DIR / "annotations.json", "w") as f:
        json.dump(annotations, f, indent=2)

    # 2. Mismatch Dataset
    print("\n[PHASE 2] Building Mismatch Profile Sets...")
    matched_dir = MISMATCH_DIR / "train" / "matched"
    mismatched_dir = MISMATCH_DIR / "train" / "mismatched"
    matched_dir.mkdir(parents=True, exist_ok=True)
    mismatched_dir.mkdir(parents=True, exist_ok=True)

    # Generate Matched Profiles
    for i in range(5):
        profile_name = _random_name()
        profile_dob = _random_dob()
        p_dir = matched_dir / f"profile_{i:03d}"
        p_dir.mkdir()
        generate_aadhaar(str(p_dir / "aadhaar.png"), 0, name_override=profile_name, dob_override=profile_dob)
        generate_pan(str(p_dir / "pan.png"), 0, name_override=profile_name, dob_override=profile_dob)

    # Generate Mismatched Profiles (Injecting Typos)
    for i in range(5):
        base_name = _random_name()
        base_dob = _random_dob()
        p_dir = mismatched_dir / f"profile_{i:03d}"
        p_dir.mkdir()
        
        # Flawless Aadhaar
        generate_aadhaar(str(p_dir / "aadhaar.png"), 0, name_override=base_name, dob_override=base_dob)
        
        # Mismatched PAN (Typo in name or dob)
        typo_name = base_name[:-1] + ("x" if base_name[-1] != "x" else "y")
        generate_pan(str(p_dir / "pan.png"), 0, name_override=typo_name, dob_override=base_dob)

    print(f"  [OK] Populated relational profile sets with positive/negative examples.")
    print(f"\n[COMPLETE] Training dataset infrastructure successfully materialized at {DATASET_DIR}")

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    print(f"RECTIF-AI Data Pipeline Executing ({count} standard samples)...\n")
    execute_pipeline(count)
