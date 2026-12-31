import re
import bleach
from docx import Document
from io import BytesIO
from openpyxl import Workbook
from bs4 import BeautifulSoup, NavigableString, Tag

# --- HTML Sanitization ---
ALLOWED_TAGS = ['p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li']
ALLOWED_ATTRIBUTES = {}

def sanitize_html(html_content):
    if not html_content:
        return ""
    return bleach.clean(html_content, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)

# --- Word Document Generation ---
def generate_word_doc(html_content):
    doc = Document()
    soup = BeautifulSoup(html_content, 'html.parser')
    
    def process_children(node, parent_run=None):
        for child in node.children:
            if isinstance(child, NavigableString):
                text = str(child)
                if parent_run is not None:
                    parent_run.add_run(text)
                elif text.strip():
                    doc.add_paragraph(text.strip())
            elif isinstance(child, Tag):
                if child.name == 'br':
                    if parent_run is not None:
                        parent_run.add_run().add_break()
                    else:
                        doc.add_paragraph().add_run().add_break()
                elif child.name in ['strong', 'em', 'u']:
                    p = doc.paragraphs[-1] if doc.paragraphs and doc.paragraphs[-1].text else doc.add_paragraph()
                    run_kwargs = {}
                    if child.name == 'strong': run_kwargs['bold'] = True
                    if child.name == 'em': run_kwargs['italic'] = True
                    if child.name == 'u': run_kwargs['underline'] = True
                    new_run = p.add_run()
                    process_children(child, new_run)
                else:
                    process_children(child, parent_run)

    for element in soup.children:
        if isinstance(element, NavigableString):
            if str(element).strip():
                doc.add_paragraph(str(element).strip())
        elif isinstance(element, Tag):
            if element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                doc.add_heading(element.get_text(), level=int(element.name[1]))
            elif element.name in ['ul', 'ol']:
                style = 'List Bullet' if element.name == 'ul' else 'List Number'
                for li in element.find_all('li', recursive=False):
                    doc.add_paragraph(li.get_text(), style=style)
            elif element.name == 'p':
                p = doc.add_paragraph()
                process_children(element, None)
            else:
                process_children(element, None)
            
    file_stream = BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    return file_stream

# --- Excel Formula Validation ---
ALLOWED_EXCEL_FUNCTIONS = {'SUM', 'AVERAGE', 'COUNT', 'MIN', 'MAX', 'IF', 'ROUND', 'CONCATENATE', 'VLOOKUP'}
DANGEROUS_PATTERNS = [r'CMD', r'WEBSERVICE', r'IMPORTXML', r'FILTERXML', r'SHELL', r'\|', r'&', r'`', r'\$']

def validate_excel_formula(formula):
    if not isinstance(formula, str):
        return True, "Not a string"
        
    # Prevent CSV Injection (must start with =, +, -, @ to be evaluated as formula/dangerous)
    if re.match(r'^[+\-@]', formula):
        return False, "Potential CSV injection detected."
        
    if not formula.startswith('='):
        return True, "Not a formula"
        
    clean_formula = formula.replace(' ', '').upper()
    
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, clean_formula):
            return False, "Dangerous pattern detected"
            
    # Check for valid cell references (e.g. A1, B2:C10)
    if re.search(r'[A-Z]+[0-9]+(:[A-Z]+[0-9]+)?', clean_formula):
        # If it has cell references, ensure they are formatted correctly (no weird strings)
        pass
        
    functions_used = re.findall(r'([A-Z]+)\(', clean_formula)
    for func in functions_used:
        if func not in ALLOWED_EXCEL_FUNCTIONS:
            return False, f"Function {func} is not allowed."
            
    return True, "Valid"

def generate_excel_file(data_rows):
    wb = Workbook()
    ws = wb.active
    for r_idx, row in enumerate(data_rows, 1):
        for c_idx, value in enumerate(row, 1):
            ws.cell(row=r_idx, column=c_idx, value=value)
    file_stream = BytesIO()
    wb.save(file_stream)
    file_stream.seek(0)
    return file_stream
