"""
Contract Risk Detection API
Analyzes employment contracts and flags risky clauses
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import torch
from transformers import DistilBertTokenizer, DistilBertForSequenceClassification
import pdfplumber
from docx import Document
import re
import json
import os

# ========== LOAD MODEL AT STARTUP ==========
MODEL_PATH = "./models/clause-classifier"

print("🔥 Loading model...")
tokenizer = DistilBertTokenizer.from_pretrained(MODEL_PATH)
model = DistilBertForSequenceClassification.from_pretrained(MODEL_PATH)
model.eval()  # Set to evaluation mode

# Load label mappings
with open(f"{MODEL_PATH}/label_mapping.json", "r") as f:
    label_mapping = json.load(f)
    id2label = {int(k): v for k, v in label_mapping['id2label'].items()}

print("✅ Model loaded successfully!")

# ========== RISK RULES (RULE-BASED LOGIC) ==========
RISK_RULES = {
    "TERMINATION": [
        {
            "keywords": ["without notice", "immediate termination", "at will", "without cause"],
            "risk": "HIGH",
            "reason": "Termination without notice or cause detected"
        },
        {
            "keywords": ["30 days", "notice period", "reasonable notice"],
            "risk": "MEDIUM",
            "reason": "Standard termination clause with notice period"
        }
    ],
    "CONFIDENTIALITY": [
        {
            "keywords": ["perpetual", "indefinite", "in perpetuity", "unlimited"],
            "risk": "HIGH",
            "reason": "Open-ended confidentiality obligation detected"
        },
        {
            "keywords": ["2 years", "3 years", "reasonable period"],
            "risk": "MEDIUM",
            "reason": "Time-limited confidentiality obligation"
        }
    ],
    "LIABILITY_LIMITATION": [
        {
            "keywords": ["unlimited liability", "full liability", "no limitation"],
            "risk": "HIGH",
            "reason": "Unlimited liability exposure detected"
        },
        {
            "keywords": ["limited to", "shall not exceed", "capped at"],
            "risk": "MEDIUM",
            "reason": "Liability is capped"
        }
    ],
    "INDEMNITY": [
        {
            "keywords": ["indemnify", "hold harmless", "defend against"],
            "risk": "HIGH",
            "reason": "Employee must indemnify employer"
        }
    ],
    "NON_SOLICITATION": [
        {
            "keywords": ["perpetual", "indefinite", "unlimited"],
            "risk": "HIGH",
            "reason": "Open-ended non-solicitation clause"
        },
        {
            "keywords": ["1 year", "2 years", "12 months"],
            "risk": "MEDIUM",
            "reason": "Time-limited non-solicitation"
        }
    ],
    "INTELLECTUAL_PROPERTY": [
        {
            "keywords": ["all rights", "exclusive ownership", "in perpetuity"],
            "risk": "HIGH",
            "reason": "Broad IP assignment clause"
        }
    ]
}

# Ambiguous language detection
AMBIGUOUS_KEYWORDS = [
    "reasonable", "as required", "from time to time", "as needed",
    "appropriate", "sufficient", "adequate", "satisfactory"
]

# ========== FASTAPI APP ==========
app = FastAPI(
    title="Contract Risk Detection API",
    description="Analyzes employment contracts for risky clauses",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== RESPONSE MODELS ==========
class FlaggedClause(BaseModel):
    clause_id: int
    clause_type: str
    risk_level: str
    reason: str
    text: str
    confidence: float
    has_ambiguous_language: bool
    ambiguous_terms: List[str]

class AnalysisResponse(BaseModel):
    total_clauses_detected: int
    flagged_clauses: List[FlaggedClause]
    annotated_text: str
    summary: dict

# ========== TEXT EXTRACTION ==========
def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from PDF"""
    import io
    pdf_file = io.BytesIO(file_content)
    text = ""
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file_content: bytes) -> str:
    """Extract text from DOCX"""
    import io
    docx_file = io.BytesIO(file_content)
    doc = Document(docx_file)
    text = "\n".join([para.text for para in doc.paragraphs])
    return text

# ========== CLAUSE SEGMENTATION ==========
def segment_into_clauses(text: str) -> List[dict]:
    """
    Split contract into individual clauses using rule-based logic
    """
    clauses = []
    
    # Split by numbered sections (1., 2., 3.1, etc.)
    pattern = r'(?=\d+\.(?:\d+\.?)?\s+[A-Z])'
    sections = re.split(pattern, text)
    
    # Also split by common headings
    heading_pattern = r'(?=[A-Z][A-Z\s]+:)'
    
    clause_id = 1
    for section in sections:
        section = section.strip()
        if len(section) < 20:  # Skip very short segments
            continue
        
        # Further split by headings
        subsections = re.split(heading_pattern, section)
        for subsection in subsections:
            subsection = subsection.strip()
            if len(subsection) >= 30:  # Minimum clause length
                clauses.append({
                    "clause_id": clause_id,
                    "text": subsection,
                    "start_pos": text.find(subsection),
                    "end_pos": text.find(subsection) + len(subsection)
                })
                clause_id += 1
    
    return clauses

# ========== CLAUSE CLASSIFICATION ==========
def classify_clause(text: str) -> tuple:
    """
    Use fine-tuned model to classify clause type
    Returns: (label, confidence)
    """
    inputs = tokenizer(
        text, 
        return_tensors="pt", 
        truncation=True, 
        max_length=256,
        padding=True
    )
    
    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.softmax(outputs.logits, dim=1)
        confidence, predicted = torch.max(probs, 1)
    
    label = id2label[predicted.item()]
    confidence_score = confidence.item()
    
    return label, confidence_score

# ========== RISK ASSESSMENT ==========
def assess_risk(clause_type: str, clause_text: str) -> tuple:
    """
    Apply rule-based risk assessment
    Returns: (risk_level, reason)
    """
    if clause_type not in RISK_RULES:
        return "LOW", "Standard clause"
    
    clause_lower = clause_text.lower()
    
    for rule in RISK_RULES[clause_type]:
        for keyword in rule["keywords"]:
            if keyword.lower() in clause_lower:
                return rule["risk"], rule["reason"]
    
    return "LOW", "Standard clause"

# ========== AMBIGUOUS LANGUAGE DETECTION ==========
def detect_ambiguous_language(text: str) -> tuple:
    """
    Detect vague or ambiguous terms
    Returns: (has_ambiguous, list_of_terms)
    """
    text_lower = text.lower()
    found_terms = []
    
    for term in AMBIGUOUS_KEYWORDS:
        if term in text_lower:
            found_terms.append(term)
    
    return len(found_terms) > 0, found_terms

# ========== MAIN ANALYSIS ENDPOINT ==========
@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_contract(file: UploadFile = File(...)):
    """
    Analyze employment contract for risky clauses
    """
    try:
        # Read file
        content = await file.read()
        
        # Extract text based on file type
        if file.filename.endswith('.pdf'):
            text = extract_text_from_pdf(content)
        elif file.filename.endswith('.docx'):
            text = extract_text_from_docx(content)
        elif file.filename.endswith('.txt'):
            text = content.decode('utf-8')
        else:
            raise HTTPException(400, "Unsupported file format. Use PDF, DOCX, or TXT")
        
        # Segment into clauses
        clauses = segment_into_clauses(text)
        
        if not clauses:
            raise HTTPException(400, "No clauses detected in document")
        
        # Analyze each clause
        flagged_clauses = []
        annotated_text = text
        
        for clause in clauses:
            clause_text = clause['text']
            
            # Classify clause type (ML)
            clause_type, confidence = classify_clause(clause_text)
            
            # Skip if not a relevant clause
            if clause_type == "NO_CLAUSE_RELEVANT":
                continue
            
            # Assess risk (Rule-based)
            risk_level, reason = assess_risk(clause_type, clause_text)
            
            # Detect ambiguous language
            has_ambiguous, ambiguous_terms = detect_ambiguous_language(clause_text)
            
            # Only flag if HIGH or MEDIUM risk, or has ambiguous language
            if risk_level in ["HIGH", "MEDIUM"] or has_ambiguous:
                # Use a better reason if it's only flagged for ambiguity
                display_reason = reason
                if has_ambiguous and risk_level == "LOW":
                    display_reason = f"Ambiguous terms: {', '.join(ambiguous_terms)}"
                
                flagged_clauses.append(FlaggedClause(
                    clause_id=clause['clause_id'],
                    clause_type=clause_type,
                    risk_level=risk_level,
                    reason=display_reason,
                    text=clause_text[:200] + "..." if len(clause_text) > 200 else clause_text,
                    confidence=round(confidence, 3),
                    has_ambiguous_language=has_ambiguous,
                    ambiguous_terms=ambiguous_terms
                ))
                
                # Highlight in original text
                highlight = f'<mark class="risk-{risk_level.lower()}">{clause_text}</mark>'
                annotated_text = annotated_text.replace(clause_text, highlight, 1)
        
        # Generate summary
        summary = {
            "total_clauses": len(clauses),
            "flagged_clauses": len(flagged_clauses),
            "high_risk": sum(1 for c in flagged_clauses if c.risk_level == "HIGH"),
            "medium_risk": sum(1 for c in flagged_clauses if c.risk_level == "MEDIUM"),
            "clauses_with_ambiguous_language": sum(1 for c in flagged_clauses if c.has_ambiguous_language)
        }
        
        return AnalysisResponse(
            total_clauses_detected=len(clauses),
            flagged_clauses=flagged_clauses,
            annotated_text=annotated_text,
            summary=summary
        )
    
    except Exception as e:
        raise HTTPException(500, f"Analysis failed: {str(e)}")

# ========== HEALTH CHECK ==========
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "model_path": MODEL_PATH
    }

@app.get("/")
async def root():
    return {
        "message": "Contract Risk Detection API",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "/analyze (POST)",
            "health": "/health (GET)"
        }
    }