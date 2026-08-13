import qrcode
from io import BytesIO

def generate_qris(amount, merchant_name="PIKEY STORE"):
    """
    Generate QRIS static EMVCo data string.
    DANA / GOPAY merchant dummy.
    """
    # Standard QRIS EMVCo template
    qris_data = (
        "000201"                                # Payload Indicator
        "010211"                                # Point of Initiation Method (11 = static)
        "26570014ID.CO.QRIS.WWW0215ID10200000000030303" # Global Unique Identifier (Merchant ID)
        "510215000400000000000"                 # Payment Network Specific
        "52045999"                              # Merchant Category Code
        "5303360"                               # Transaction Currency (360 = IDR)
        f"54{len(str(amount)):02d}{amount}"     # Transaction Amount
        "5802ID"                                # Country Code
        f"59{len(merchant_name):02d}{merchant_name}" # Merchant Name
        "6007JAKARTA"                           # Merchant City
        "610512345"                             # Postal Code
        "62070703A01"                           # Additional Data Field
        "6304"                                  # CRC 16 Placeholder
    )
    
    # Calculate CRC16 CCITT
    crc = crc16_ccitt(qris_data)
    full_qris = f"{qris_data}{crc:04X}"
    
    # Generate QR Code image
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(full_qris)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    bio = BytesIO()
    img.save(bio, 'PNG')
    bio.seek(0)
    return bio

def crc16_ccitt(data: str) -> int:
    crc = 0xFFFF
    for char in data:
        crc = crc ^ (ord(char) << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc = crc << 1
            crc = crc & 0xFFFF
    return crc
