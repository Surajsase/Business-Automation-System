import io
import csv
from pypdf import PdfReader
from docx import Document
from PIL import Image

try:
    import pytesseract
except ImportError:
    pytesseract = None

class FileProcessorService:
    def parse_pdf(self, file_bytes: bytes) -> str:
        try:
            pdf_file = io.BytesIO(file_bytes)
            reader = PdfReader(pdf_file)
            text = ""
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            return text.strip()
        except Exception as e:
            return f"[Error parsing PDF: {str(e)}]"

    def parse_docx(self, file_bytes: bytes) -> str:
        try:
            docx_file = io.BytesIO(file_bytes)
            doc = Document(docx_file)
            text = ""
            for para in doc.paragraphs:
                if para.text:
                    text += para.text + "\n"
            return text.strip()
        except Exception as e:
            return f"[Error parsing DOCX: {str(e)}]"

    def parse_csv(self, file_bytes: bytes) -> str:
        try:
            # Try to decode utf-8 or fallback to latin-1
            try:
                decoded = file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                decoded = file_bytes.decode("latin-1")
            
            csv_file = io.StringIO(decoded)
            reader = csv.reader(csv_file)
            text_lines = []
            for row in reader:
                text_lines.append(", ".join(row))
            return "\n".join(text_lines).strip()
        except Exception as e:
            return f"[Error parsing CSV: {str(e)}]"

    def parse_txt(self, file_bytes: bytes) -> str:
        try:
            try:
                return file_bytes.decode("utf-8").strip()
            except UnicodeDecodeError:
                return file_bytes.decode("latin-1").strip()
        except Exception as e:
            return f"[Error parsing TXT: {str(e)}]"

    def parse_image_ocr(self, file_bytes: bytes) -> str:
        try:
            image = Image.open(io.BytesIO(file_bytes))
            if pytesseract:
                # Run OCR
                text = pytesseract.image_to_string(image)
                return text.strip()
            else:
                return "[OCR Engine Not Available: pytesseract library is not loaded]"
        except Exception as e:
            # Return graceful error message in case tesseract binary is not on host path
            return f"[OCR Fallback - Tesseract binary or parsing error: {str(e)}]"

file_processor = FileProcessorService()
