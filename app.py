import os
import json
import uuid
import datetime
import re
from flask import Flask, render_template, request, jsonify, send_from_directory
import google.generativeai as genai
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configure Gemini AI
API_KEY = os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    print("WARNING: GOOGLE_API_KEY not found in environment variables.")

genai.configure(api_key=API_KEY)

# Ensure generated reports directory exists
REPORTS_DIR = os.path.join(os.getcwd(), 'generated_reports')
if not os.path.exists(REPORTS_DIR):
    os.makedirs(REPORTS_DIR)

model = genai.GenerativeModel('gemini-2.5-flash')

def generate_report_content(topic, pages, level):
    pages = int(pages)
    prompt = f"""
    You are a distinguished academic professor.

    Write a high-quality, formal academic report on the topic "{topic}"
    for {level} level students.

   The report should be written to TARGET approximately {pages} academic pages.

Page interpretation rules:
    - 1 academic page = 450-500 words

    - The report length should SCALE with the page value
    - Small variation (±20%) is acceptable and expected

    Hard constraints:
    - Do NOT exceed {pages} x 500 words
    - Do NOT artificially inflate content to reach page count
    - Prioritize clarity and academic quality over length

    If the requested page count is large, distribute content evenly across     sections
    instead of making individual sections excessively long.
    

    Structure the report with the following clear section headers (do not use Markdown formatting like ** or #, just write the header on its own line):
    Title: [Insert Title Here]
    Abstract
    Introduction
    Problem Statement
    Objectives
    Literature Review
    Methodology
    Results and Discussion
    Conclusion
    Future Scope
    References

    Use professional academic English.
    Avoid repetition.
    """

    try:
        response = model.generate_content(prompt)

        if not response or not response.text:
            raise ValueError("Empty response from Gemini")

        return response.text

    except Exception as e:
        print("Error generating AI content:", e)
        import traceback
        traceback.print_exc()
        return None

def parse_text_to_structure(text):
    """
    Attempts to parse the plain text report into a structure for better formatting.
    Falls back to simple paragraphs if parsing fails.
    """
    lines = text.split('\n')
    structured_data = {
        "title": "Academic Report", # Default
        "content_blocks": []
    }
    
    current_block = []
    
    # Simple heuristic: Lines that are short and capitalized might be headers
    # Or simplified: just treat everything as paragraphs, but look for "Title:"
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.lower().startswith("title:"):
            structured_data["title"] = line[6:].strip()
        else:
             # Check if it looks like a header (short, title case, no end punctuation)
            if len(line) < 50 and line[0].isupper() and not line.endswith('.'):
                 structured_data["content_blocks"].append({"type": "heading", "text": line})
            else:
                 structured_data["content_blocks"].append({"type": "paragraph", "text": line})
                 
    return structured_data

def create_pdf(text_content, filename):
    """
    Generates a PDF file from the report text.
    """
    filepath = os.path.join(REPORTS_DIR, filename)
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Parse text for better formatting
    data = parse_text_to_structure(text_content)

    # Title
    title_style = styles['Title']
    story.append(Paragraph(data['title'], title_style))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Date: {datetime.date.today()}", styles['Normal']))
    story.append(Spacer(1, 24))

    # Content
    for block in data['content_blocks']:
        if block['type'] == 'heading':
            story.append(Spacer(1, 12))
            story.append(Paragraph(block['text'], styles['Heading2']))
            story.append(Spacer(1, 6))
        else:
            story.append(Paragraph(block['text'], styles['BodyText']))
            story.append(Spacer(1, 6))

    doc.build(story)
    return filepath

def create_docx(text_content, filename):
    """
    Generates a Word document from the report text.
    """
    filepath = os.path.join(REPORTS_DIR, filename)
    doc = Document()
    
    data = parse_text_to_structure(text_content)

    # Title
    doc.add_heading(data['title'], 0)
    doc.add_paragraph(f"Date: {datetime.date.today()}")

    # Content
    for block in data['content_blocks']:
        if block['type'] == 'heading':
            doc.add_heading(block['text'], level=1)
        else:
            doc.add_paragraph(block['text'])

    doc.save(filepath)
    return filepath

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate-report', methods=['POST'])
def generate_report():
    try:
        data = request.get_json()
        print("Incoming data:", data)

        topic = data.get("topic")
        pages = data.get("pages", 5)
        level = data.get("level", "College")

        if not topic:
             return jsonify({"error": "Topic is required"}), 400

        content = generate_report_content(topic, pages, level)

        if content is None:
            return jsonify({"error": "AI generation failed"}), 500

        # Generate File Names
        base_name = f"Report_{uuid.uuid4().hex[:8]}"
        pdf_name = f"{base_name}.pdf"
        docx_name = f"{base_name}.docx"

        # Create Files
        create_pdf(content, pdf_name)
        create_docx(content, docx_name)

        return jsonify({
            "message": "Report generated successfully",
            "pdf_url": f"/download/{pdf_name}",
            "docx_url": f"/download/{docx_name}",
            "preview": content # Sending back text for potential frontend preview
        })

    except Exception as e:
        print("🔥 ROUTE ERROR:", e)
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(REPORTS_DIR, filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
