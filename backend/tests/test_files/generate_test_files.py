# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""Generate test files for parsing tests."""
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# Create a sample DOCX file
def create_sample_docx():
    doc = Document()
    doc.add_heading('Sample DOCX Document', 0)

    doc.add_paragraph('This is a sample DOCX file for testing the document parsing system.')

    doc.add_heading('Section 1: Introduction', level=1)
    doc.add_paragraph(
        'The parsing system can extract text from Microsoft Word documents. '
        'This paragraph contains multiple sentences to test proper extraction.'
    )

    doc.add_heading('Section 2: Features', level=1)
    doc.add_paragraph('Key features include:')
    doc.add_paragraph('Bullet point 1: Text extraction', style='List Bullet')
    doc.add_paragraph('Bullet point 2: Word counting', style='List Bullet')
    doc.add_paragraph('Bullet point 3: Status tracking', style='List Bullet')

    doc.add_heading('Section 3: Conclusion', level=1)
    doc.add_paragraph(
        'This document demonstrates the parsing capabilities. '
        'The system should correctly extract all paragraphs and headings.'
    )

    doc.save('tests/test_files/sample.docx')
    print("✅ Created sample.docx")


# Create a sample PDF with text
def create_sample_pdf():
    c = canvas.Canvas('tests/test_files/sample.pdf', pagesize=letter)
    width, height = letter

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 100, "Sample PDF Document")

    # Content
    c.setFont("Helvetica", 12)
    y_position = height - 150

    text_lines = [
        "This is a sample PDF file for testing the document parsing system.",
        "",
        "Section 1: Introduction",
        "The parsing system can extract text from PDF documents.",
        "This paragraph contains multiple sentences to test proper extraction.",
        "",
        "Section 2: Features",
        "- Text extraction from selectable PDFs",
        "- Word counting functionality",
        "- Error detection for image-only PDFs",
        "",
        "Section 3: Conclusion",
        "This document demonstrates PDF parsing capabilities.",
        "The system should correctly extract all text content.",
    ]

    for line in text_lines:
        c.drawString(100, y_position, line)
        y_position -= 20

    c.save()
    print("✅ Created sample.pdf")


if __name__ == "__main__":
    create_sample_docx()
    create_sample_pdf()
    print("\n✅ All test files created successfully!")
