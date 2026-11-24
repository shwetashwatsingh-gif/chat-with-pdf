from pypdf import PdfReader

def extract_pdf_reader(file):
    pdf_reader=PdfReader(file)

    extracted_text=""
    for page_number,page in enumerate(pdf_reader.pages):
        text=page.extract_text()

        if text:
            extracted_text += text + "\n"

    return extracted_text
     