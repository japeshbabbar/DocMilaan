import os
import json
import random
from faker import Faker
from PIL import Image, ImageDraw, ImageFont

# Initialize Indian Locale Faker
fake = Faker('en_IN')

# Document Classes
DOC_TYPES = ['sale_deed', 'khata_certificate', 'encumbrance_certificate', 'tax_receipt']

OUTPUT_DIR = "dataset/synthetic_docs"
os.makedirs(OUTPUT_DIR, exist_ok=True)
for doc in DOC_TYPES:
    os.makedirs(f"{OUTPUT_DIR}/images/{doc}", exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/annotations", exist_ok=True)

# We define the canvas size (A4 at 150 DPI approx)
CANVAS_W, CANVAS_H = 1240, 1754

def get_font(size=30, bold=False):
    try:
        if bold:
            return ImageFont.truetype("arialbd.ttf", size)
        return ImageFont.truetype("arial.ttf", size)
    except IOError:
        return ImageFont.load_default()

def draw_text_with_bbox(draw, text, x, y, font, annotations, label, image_id):
    bbox = draw.textbbox((x, y), text, font=font)
    draw.text((x, y), text, fill="black", font=font)
    annotations.append({
        "image_id": image_id,
        "label": label,
        "text": text,
        "bbox": [bbox[0], bbox[1], bbox[2], bbox[3]]
    })
    return bbox[3]

def generate_sale_deed(image_id, annotations):
    img = Image.new('RGB', (CANVAS_W, CANVAS_H), color='white')
    draw = ImageDraw.Draw(img)
    font_title = get_font(50, bold=True)
    font_body = get_font(30)
    
    y = 100
    y = draw_text_with_bbox(draw, "GOVERNMENT OF INDIA e-STAMP", 250, y, font_title, annotations, "HEADER", image_id) + 80
    y = draw_text_with_bbox(draw, "DEED OF ABSOLUTE SALE", 350, y, font_title, annotations, "DOC_TITLE", image_id) + 100
    
    date_str = fake.date_between(start_date='-5y', end_date='today').strftime("%d-%B-%Y")
    intro_variations = [
        f"This Deed of Sale is executed on {date_str} at {fake.city()}",
        f"This Indenture made on the {date_str} in the city of {fake.city()}",
        f"Deed of Conveyance drafted on {date_str} by {fake.name()}"
    ]
    y = draw_text_with_bbox(draw, random.choice(intro_variations), 100, y, font_body, annotations, "EXECUTION_DATE_CLAUSE", image_id) + 60
    
    y = draw_text_with_bbox(draw, "BY AND BETWEEN", 450, y, get_font(30, bold=True), annotations, "DIVIDER", image_id) + 60
    
    seller_name = fake.name()
    y = draw_text_with_bbox(draw, f"1. {seller_name}, Age {random.randint(30, 70)} years", 100, y, font_body, annotations, "SELLER_NAME", image_id) + 40
    y = draw_text_with_bbox(draw, f"Residing at {fake.address().replace(chr(10), ', ')}", 100, y, font_body, annotations, "SELLER_ADDRESS", image_id) + 40
    y = draw_text_with_bbox(draw, "Hereinafter referred to as the 'VENDOR'", 100, y, font_body, annotations, "ROLE_SELLER", image_id) + 80

    buyer_name = fake.name()
    y = draw_text_with_bbox(draw, f"2. {buyer_name}, Age {random.randint(25, 60)} years", 100, y, font_body, annotations, "BUYER_NAME", image_id) + 40
    y = draw_text_with_bbox(draw, f"Residing at {fake.address().replace(chr(10), ', ')}", 100, y, font_body, annotations, "BUYER_ADDRESS", image_id) + 40
    y = draw_text_with_bbox(draw, "Hereinafter referred to as the 'PURCHASER'", 100, y, font_body, annotations, "ROLE_BUYER", image_id) + 80
    
    price = random.randint(10, 500) * 100000
    price_variations = [
        f"Total Consideration Amount: Rs. {price:,}/-",
        f"Sale Price Fixed at: {price}/-",
        f"Agreed Value: Rupees {price:,}"
    ]
    y = draw_text_with_bbox(draw, random.choice(price_variations), 100, y, get_font(35, bold=True), annotations, "CONSIDERATION_AMOUNT", image_id) + 80
    
    prop_id = f"PID-{random.randint(1000,9999)}-{random.randint(10000,99999)}"
    y = draw_text_with_bbox(draw, f"Schedule Property ID / Khata No: {prop_id}", 100, y, font_body, annotations, "PROPERTY_ID", image_id) + 60

    img.save(f"{OUTPUT_DIR}/images/sale_deed/{image_id}.jpg", "JPEG", quality=85)

def generate_khata(image_id, annotations):
    img = Image.new('RGB', (CANVAS_W, CANVAS_H), color='white')
    draw = ImageDraw.Draw(img)
    font_title = get_font(40, bold=True)
    font_body = get_font(30)
    
    y = 150
    y = draw_text_with_bbox(draw, "BRUHAT BENGALURU MAHANAGARA PALIKE", 150, y, font_title, annotations, "HEADER", image_id) + 60
    y = draw_text_with_bbox(draw, "'B' KHATA CERTIFICATE", 380, y, get_font(35, bold=True), annotations, "DOC_TITLE", image_id) + 120
    
    y = draw_text_with_bbox(draw, f"Ref No: BBMP/KHT/{random.randint(1000,9999)}", 100, y, font_body, annotations, "REF_NO", image_id) + 60
    
    owner_name = fake.name()
    y = draw_text_with_bbox(draw, f"Name of Owner: {owner_name}", 100, y, font_body, annotations, "OWNER_NAME", image_id) + 50
    
    prop_id = f"{random.randint(10,99)}-{random.randint(1,9)}-{random.randint(100,999)}"
    y = draw_text_with_bbox(draw, f"Property PID No: {prop_id}", 100, y, font_body, annotations, "PROPERTY_ID", image_id) + 50
    
    y = draw_text_with_bbox(draw, f"Ward No: {random.randint(1, 198)}", 100, y, font_body, annotations, "WARD_NO", image_id) + 50
    
    area = random.randint(500, 4000)
    y = draw_text_with_bbox(draw, f"Total Area (Sq.Ft): {area}", 100, y, font_body, annotations, "TOTAL_AREA", image_id) + 50
    
    tax = int(area * 12.5)
    y = draw_text_with_bbox(draw, f"Total Tax Assessed: Rs. {tax}/-", 100, y, font_body, annotations, "TAX_ASSESSED", image_id) + 150
    
    y = draw_text_with_bbox(draw, "Revenue Officer Signature", 750, y, font_body, annotations, "SIGNATURE_BLOCK", image_id)

    img.save(f"{OUTPUT_DIR}/images/khata_certificate/{image_id}.jpg", "JPEG", quality=85)

def generate_ec(image_id, annotations):
    img = Image.new('RGB', (CANVAS_W, CANVAS_H), color='white')
    draw = ImageDraw.Draw(img)
    font_title = get_font(40, bold=True)
    font_body = get_font(30)
    
    y = 100
    y = draw_text_with_bbox(draw, "DEPARTMENT OF REGISTRATION AND STAMPS", 180, y, font_title, annotations, "HEADER", image_id) + 80
    
    is_nil = random.choice([True, False])
    title = "FORM NO. 16 (NIL ENCUMBRANCE CERTIFICATE)" if is_nil else "FORM NO. 15 (ENCUMBRANCE CERTIFICATE)"
    
    y = draw_text_with_bbox(draw, title, 200, y, get_font(35, bold=True), annotations, "DOC_TITLE", image_id) + 120
    
    y = draw_text_with_bbox(draw, f"Application No: EC-{random.randint(100000, 999999)}", 100, y, font_body, annotations, "APP_NO", image_id) + 60
    
    y = draw_text_with_bbox(draw, f"Property Description: Plot {random.randint(1,100)}, Sector {random.randint(1,15)}, {fake.city()}", 100, y, font_body, annotations, "PROPERTY_DESC", image_id) + 80
    
    if is_nil:
        y = draw_text_with_bbox(draw, "This is to certify that no acts or encumbrances affecting the said property", 100, y, font_body, annotations, "STATUS_TEXT", image_id) + 40
        y = draw_text_with_bbox(draw, "have been found during the search period.", 100, y, font_body, annotations, "STATUS_TEXT_2", image_id) + 80
    else:
        y = draw_text_with_bbox(draw, "Encumbrances Found:", 100, y, get_font(30, bold=True), annotations, "STATUS_HEADER", image_id) + 60
        y = draw_text_with_bbox(draw, f"1. Mortgage to SBI Bank for Rs. {random.randint(10,50)*100000}/-", 120, y, font_body, annotations, "ENC_ENTRY", image_id) + 50
        y = draw_text_with_bbox(draw, f"   Executed on: {fake.date_this_decade()}", 120, y, font_body, annotations, "ENC_DATE", image_id) + 80

    img.save(f"{OUTPUT_DIR}/images/encumbrance_certificate/{image_id}.jpg", "JPEG", quality=85)

def generate_tax(image_id, annotations):
    img = Image.new('RGB', (CANVAS_W, CANVAS_H), color='white')
    draw = ImageDraw.Draw(img)
    font_title = get_font(40, bold=True)
    font_body = get_font(30)
    
    y = 150
    y = draw_text_with_bbox(draw, "PROPERTY TAX PAYMENT RECEIPT", 280, y, font_title, annotations, "DOC_TITLE", image_id) + 100
    
    y = draw_text_with_bbox(draw, f"Receipt No: TX-{random.randint(10000,99999)}", 100, y, font_body, annotations, "RECEIPT_NO", image_id) + 60
    y = draw_text_with_bbox(draw, f"Payment Date: {fake.date_this_year()}", 100, y, font_body, annotations, "PAYMENT_DATE", image_id) + 60
    
    owner_name = fake.name()
    y = draw_text_with_bbox(draw, f"Received with thanks from: {owner_name}", 100, y, font_body, annotations, "OWNER_NAME", image_id) + 60
    
    prop_id = f"{random.randint(100,999)}/{random.randint(10,99)}/{random.randint(1,9)}"
    y = draw_text_with_bbox(draw, f"Towards Property ID: {prop_id}", 100, y, font_body, annotations, "PROPERTY_ID", image_id) + 60
    
    # Introduce intentional OCR noise variance in some formats
    amt_label = random.choice(["Amount Paid:", "Amt Pd:", "Amunt Paid:"])
    y = draw_text_with_bbox(draw, f"{amt_label} Rs. {random.randint(1000, 50000)}/-", 100, y, get_font(35, bold=True), annotations, "AMOUNT_PAID", image_id) + 80
    
    payment_mode = random.choice(["UPI Transfer", "Demand Draft", "Cash at Counter", "Net Banking"])
    y = draw_text_with_bbox(draw, f"Mode of Payment: {payment_mode}", 100, y, font_body, annotations, "PAYMENT_MODE", image_id)

    img.save(f"{OUTPUT_DIR}/images/tax_receipt/{image_id}.jpg", "JPEG", quality=85)

def generate_all_datasets(count_per_type=10):
    all_annotations = []
    
    print(f"Generating synthetic documents (Count: {count_per_type} each)...")
    
    for i in range(count_per_type):
        generate_sale_deed(f"sale_deed_{i:04d}", all_annotations)
        generate_khata(f"khata_cert_{i:04d}", all_annotations)
        generate_ec(f"ec_{i:04d}", all_annotations)
        generate_tax(f"tax_receipt_{i:04d}", all_annotations)
        
    with open(f"{OUTPUT_DIR}/annotations/synthetic_labels.json", "w") as f:
        json.dump(all_annotations, f, indent=4)
        
    print(f"Success: Generated {count_per_type * 4} documents!")
    print(f"Success: Images and bounding-box annotations saved to {OUTPUT_DIR}")

if __name__ == "__main__":
    generate_all_datasets(10)
