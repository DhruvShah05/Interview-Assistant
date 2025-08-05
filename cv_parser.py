from PyPDF2 import PdfReader
from io import BytesIO

def parse_cv(file_bytes, filename):
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))
        text = " ".join([page.extract_text() for page in reader.pages if page.extract_text()])
        return text
    else:
        return file_bytes.decode("utf-8")