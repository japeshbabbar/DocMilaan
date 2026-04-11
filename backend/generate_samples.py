"""Generate sample test documents for OCR testing."""
from PIL import Image, ImageDraw, ImageFont
import os

BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sample_docs")

def create_sample_aadhaar(name, dob, out_dir):
    """Create a sample Aadhaar card image."""
    img = Image.new("RGB", (900, 650), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 80], fill="#FF6600")
    draw.text((30, 20), "GOVERNMENT OF INDIA", fill="white")
    draw.text((30, 45), "UNIQUE IDENTIFICATION AUTHORITY OF INDIA", fill="white")

    lines = [
        ("Name:", name),
        ("DOB:", dob),
        ("Gender:", "Male"),
        ("Aadhaar Number:", "1234 5678 9012"),
        ("", ""),
        ("Address:", "42, MG Road, Koramangala,"),
        ("", "Bangalore, Karnataka - 560034"),
    ]

    y = 120
    for label, value in lines:
        if label:
            draw.text((40, y), label, fill="#666666")
            draw.text((220, y), value, fill="#000000")
        else:
            draw.text((220, y), value, fill="#000000")
        y += 45

    draw.rectangle([0, 570, 900, 650], fill="#2E7D32")
    draw.text((30, 590), "mAadhaar - Aadhaar Card", fill="white")

    path = os.path.join(out_dir, "sample_aadhaar.png")
    img.save(path)
    return path

def create_sample_pan(name, dob, out_dir):
    """Create a sample PAN card image."""
    img = Image.new("RGB", (900, 550), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 90], fill="#1A237E")
    draw.text((30, 15), "INCOME TAX DEPARTMENT", fill="white")
    draw.text((30, 45), "GOVT. OF INDIA", fill="#BBDEFB")

    lines = [
        ("Name:", name),
        ("Father's Name:", "Mohan Lal Singh"),
        ("Date of Birth:", dob),
        ("PAN:", "ABCDE1234F"),
    ]

    y = 130
    for label, value in lines:
        draw.text((40, y), label, fill="#666666")
        draw.text((250, y), value, fill="#000000")
        y += 55

    path = os.path.join(out_dir, "sample_pan.png")
    img.save(path)
    return path

def create_sample_sale_deed(buyer_name, out_dir):
    """Create a sample Sale Deed image."""
    img = Image.new("RGB", (900, 900), "#FFF8E1")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 70], fill="#5D4037")
    draw.text((250, 20), "SALE DEED", fill="white")

    lines = [
        "SALE DEED", "",
        "This Sale Deed is executed on 10th January 2024",
        "at the Sub-Registrar Office, Koramangala, Bangalore.",
        "",
        "SELLER: Mohan Lal Singh",
        "Address: 42, MG Road, Koramangala, Bangalore - 560034",
        "",
        f"BUYER: {buyer_name}",
        "Address: 15, Residency Road, Bangalore - 560025",
        "",
        "PROPERTY DETAILS:",
        "Property situated at Survey No. 45/2, Koramangala,",
        "measuring 2400 sq ft (30 x 80 feet).",
        "",
        "SALE CONSIDERATION: Rs. 85,00,000/-",
    ]

    y = 100
    for line in lines:
        draw.text((40, y), line, fill="#333333")
        y += 32

    path = os.path.join(out_dir, "sample_sale_deed.png")
    img.save(path)
    return path


def create_sample_encumbrance(name, out_dir):
    """Create a sample Encumbrance Certificate image."""
    img = Image.new("RGB", (900, 700), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 80], fill="#2E7D32")
    draw.text((200, 15), "ENCUMBRANCE CERTIFICATE", fill="white")
    draw.text((200, 45), "Sub-Registrar Office, Koramangala", fill="#C8E6C9")

    lines = [
        ("Certificate No:", "EC-2024-BLR-05678"),
        ("Date of Issue:", "05/03/2024"),
        ("", ""),
        ("Owner Name:", name),
        ("Property Description:", "Plot No. 45/2, Survey No. 45,"),
        ("", "Koramangala, Bangalore South Taluk"),
        ("Period of Search:", "01/01/2010 to 31/12/2023"),
        ("", ""),
        ("Status:", "CERTIFICATE OF NO ENCUMBRANCE"),
        ("", "The above property is free from encumbrance"),
    ]

    y = 110
    for label, value in lines:
        if label:
            draw.text((40, y), label, fill="#666666")
            draw.text((260, y), value, fill="#000000")
        else:
            draw.text((260, y), value, fill="#000000")
        y += 40

    draw.rectangle([0, 620, 900, 700], fill="#1B5E20")
    draw.text((30, 645), "Office of the Sub-Registrar", fill="white")

    path = os.path.join(out_dir, "sample_encumbrance.png")
    img.save(path)
    return path


def create_sample_property_tax(name, out_dir):
    """Create a sample Property Tax Receipt image."""
    img = Image.new("RGB", (900, 650), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 80], fill="#E65100")
    draw.text((200, 15), "PROPERTY TAX RECEIPT", fill="white")

    lines = [
        ("Receipt No:", "PTR-2024-98765"),
        ("Payment Date:", "15/04/2024"),
        ("", ""),
        ("Owner Name:", name),
        ("Property ID:", "PID-BLR-KOR-4502"),
        ("Financial Year:", "2024-2025"),
        ("Amount Paid:", "Rs. 18,500/-"),
    ]

    y = 110
    for label, value in lines:
        if label:
            draw.text((40, y), label, fill="#666666")
            draw.text((260, y), value, fill="#000000")
        else:
            draw.text((260, y), value, fill="#000000")
        y += 40

    draw.rectangle([0, 570, 900, 650], fill="#BF360C")
    draw.text((30, 590), "BBMP - Tax Collection", fill="white")

    path = os.path.join(out_dir, "sample_property_tax.png")
    img.save(path)
    return path


def create_sample_voter_id(name, dob, out_dir):
    """Create a sample Voter ID card image."""
    img = Image.new("RGB", (900, 600), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 900, 90], fill="#1565C0")
    draw.text((30, 15), "ELECTION COMMISSION OF INDIA", fill="white")
    draw.text((650, 20), "VOTER ID", fill="white")

    lines = [
        ("Elector's Name:", name),
        ("Father's Name:", "Mohan Lal Singh"),
        ("Date of Birth:", dob),
        ("Gender:", "Male"),
        ("Voter ID Number:", "KAR0456789"),
    ]

    y = 120
    for label, value in lines:
        if label:
            draw.text((40, y), label, fill="#666666")
            draw.text((260, y), value, fill="#000000")
        else:
            draw.text((260, y), value, fill="#000000")
        y += 45

    path = os.path.join(out_dir, "sample_voter_id.png")
    img.save(path)
    return path


def generate_case_a():
    """Case A (Clean Match) - All documents match perfectly."""
    out_dir = os.path.join(BASE_DIR, "Case_A_Clean_Match")
    os.makedirs(out_dir, exist_ok=True)
    print(f"\nGenerating Case A (Clean Match) in: {out_dir}")
    print("  -> " + create_sample_aadhaar("Rajesh Kumar Singh", "15/06/1985", out_dir))
    print("  -> " + create_sample_pan("Rajesh Kumar Singh", "15/06/1985", out_dir))
    print("  -> " + create_sample_sale_deed("Rajesh Kumar Singh", out_dir))
    print("  -> " + create_sample_encumbrance("Rajesh Kumar Singh", out_dir))
    print("  -> " + create_sample_property_tax("Rajesh Kumar Singh", out_dir))
    print("  -> " + create_sample_voter_id("Rajesh Kumar Singh", "15/06/1985", out_dir))


def generate_case_b():
    """Case B (Mismatch) - Deliberate name mismatch and DOB conflict."""
    out_dir = os.path.join(BASE_DIR, "Case_B_Mismatch_Fraud")
    os.makedirs(out_dir, exist_ok=True)
    print(f"\nGenerating Case B (Mismatch) in: {out_dir}")
    print("  -> " + create_sample_aadhaar("Rajesh Kumar Singh", "15/06/1985", out_dir)) # Original identity
    print("  -> " + create_sample_pan("Rajesh Kumar Singh", "20/08/1990", out_dir))      # DOB Conflict!
    print("  -> " + create_sample_sale_deed("Rahul Kumar Singhania", out_dir))        # Name Mismatch!

if __name__ == "__main__":
    generate_case_a()
    generate_case_b()
    print("\n[SUCCESS] Custom demo cases generated according to the PRD!")
