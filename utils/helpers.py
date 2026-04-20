import base64

def encode_data(data: str) -> str:
    """Encodes a string to Base64."""
    data_bytes = data.encode('ascii')
    base64_bytes = base64.urlsafe_b64encode(data_bytes)
    return base64_bytes.decode('ascii').rstrip("=")

def decode_data(data: str) -> str:
    """Decodes a Base64 encoded string."""
    padding = '=' * (4 - len(data) % 4) if len(data) % 4 != 0 else ''
    data += padding
    base64_bytes = data.encode('ascii')
    data_bytes = base64.urlsafe_b64decode(base64_bytes)
    return data_bytes.decode('ascii')
