from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
import re
import logging
from typing import Optional, List
import os
import uuid
from datetime import datetime
from contextlib import asynccontextmanager
from peft import PeftModel
from sqlalchemy.orm import Session
from database import get_db, User as DBUser, ChatMessage as DBChatMessage, MedicalRecord as DBMedicalRecord
from rag_module import rag

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables for model and tokenizer
model = None
tokenizer = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Rural Healthcare AI Assistant...")
    success = load_model()
    if not success:
        logger.error("Failed to load model on startup")
    yield
    # Shutdown
    logger.info("Shutting down Rural Healthcare AI Assistant...")

# Initialize FastAPI app
app = FastAPI(
    title="Rural Healthcare AI Assistant",
    description="AI-powered healthcare assistant for rural communities using TinyLlama",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models for request/response
class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    intent: str
    status: str = "success"

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    device: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    name: str
    mobileNumber: str  # Frontend sends mobileNumber
    password: str
    confirmPassword: Optional[str] = None  # Frontend sends this but we don't use it
    birthdate: Optional[str] = None
    preferredLanguage: Optional[str] = "hi"  # Frontend sends preferredLanguage
    village: Optional[str] = None
    age: Optional[int] = None
    
    class Config:
        # Allow field aliases for backward compatibility
        alias_generator = lambda string: string.replace("mobileNumber", "mobile_number").replace("preferredLanguage", "preferred_language")
        populate_by_name = True

class User(BaseModel):
    id: str
    name: str
    mobile_number: str
    village: Optional[str] = None
    age: Optional[int] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class MedicalHistoryRecord(BaseModel):
    id: Optional[str] = None
    user_id: str
    condition: str
    symptoms: str
    diagnosis: Optional[str] = None
    treatment: Optional[str] = None
    date: str
    notes: Optional[str] = None

class ChatMessage(BaseModel):
    text: str
    sender: str
    timestamp: str
    language: str = "hi"

# Authentication helper
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    # In production, validate JWT token here
    # For now, we'll use a simple token lookup where token is the user ID
    user = db.query(DBUser).filter(DBUser.id == token).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def classify_input(text):
    """Classify user input into different intents"""
    text_lower = text.lower().strip()

    # Check for greeting
    if any(greet in text_lower for greet in ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"]):
        return "greeting"

    # Check for Q&A type
    if text_lower.startswith(("what is", "what are", "how does", "how to", "can i", "is it", "why", "which", "when")):
        return "qna"

    # Check for simplification (contains medical jargon or explicit request to simplify)
    if any(term in text_lower for term in ["explain", "simplify", "in simple words", "meaning of", "i don't understand"]):
        return "simplify"

    # Otherwise treat as symptom
    return "symptom"


def build_prompt(text, intent):
    """Build appropriate prompt based on intent"""
    if intent == "greeting":
        return "<|user|>: Hi! <|assistant|>: Hello! How can I help you with your health today?"

    if intent == "qna":
        return f"<|user|>: {text} <|assistant|>:"

    elif intent == "symptom":
        return f"<|user|>: I am experiencing the following symptoms: {text}. What could it be and what should I do? <|assistant|>:"

    elif intent == "simplify":
        return f"<|user|>: Please explain this in simple words for a rural person: {text} <|assistant|>:"

    # Default fallback
    return f"<|user|>: {text} <|assistant|>:"

def load_model():
    """Load TinyLlama model and tokenizer with 4-bit quantization"""
    global model, tokenizer
    
    try:
        logger.info("Loading TinyLlama model and tokenizer with 4-bit quantization...")
        
        # Check if CUDA is available for GPU quantization
        if torch.cuda.is_available():
            logger.info("CUDA available, using GPU quantization")
            bnb_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
            )
        else:
            logger.info("CUDA not available, using CPU with reduced precision")
            # For CPU, use regular loading with reduced precision
            bnb_config = None
        
        # Model path - adjust this path to where you store the TinyLlama model
        model_path = "models/tinyllama-final"  # Update this path as needed
        
        # Check if model exists locally, otherwise download
        if not os.path.exists(model_path):
            logger.info("Model not found locally, downloading from HuggingFace...")
            model_path = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        
        # Load tokenizer
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        
        # Check if this is a LoRA adapter model
        if os.path.exists(os.path.join(model_path, "adapter_model.safetensors")):
            logger.info("Detected LoRA adapter model, loading base model and adapter...")
            # Load base model first
            base_model_path = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
            
            if bnb_config is not None:
                # Use quantization if available
                model = AutoModelForCausalLM.from_pretrained(
                    base_model_path,
                    device_map="auto",
                    quantization_config=bnb_config,
                    trust_remote_code=True
                )
            else:
                # Use regular loading for CPU
                model = AutoModelForCausalLM.from_pretrained(
                    base_model_path,
                    device_map="auto",
                    torch_dtype=torch.float16,
                    trust_remote_code=True
                )
            
            # Load and apply LoRA adapter
            model = PeftModel.from_pretrained(model, model_path)
            logger.info("LoRA adapter loaded successfully")
        else:
            # Load regular model
            if bnb_config is not None:
                # Use quantization if available
                model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    device_map="auto",
                    quantization_config=bnb_config,
                    trust_remote_code=True
                )
            else:
                # Use regular loading for CPU
                model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    device_map="auto",
                    torch_dtype=torch.float16,
                    trust_remote_code=True
                )
        
        # Set pad token if not set
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        
        # Set model to evaluation mode
        model.eval()
        
        quantization_info = "with 4-bit quantization" if bnb_config is not None else "with CPU optimization"
        logger.info(f"Model loaded successfully on device: {model.device} {quantization_info}")
        return True
        
    except Exception as e:
        logger.error(f"Error loading model: {str(e)}")
        # Try fallback to regular loading without quantization
        try:
            logger.info("Attempting fallback to regular model loading...")
            model_path = "models/tinyllama-final"
            if not os.path.exists(model_path):
                model_path = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
            
            tokenizer = AutoTokenizer.from_pretrained(model_path)
            
            if os.path.exists(os.path.join(model_path, "adapter_model.safetensors")):
                base_model_path = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
                model = AutoModelForCausalLM.from_pretrained(
                    base_model_path,
                    device_map="auto",
                    trust_remote_code=True
                )
                model = PeftModel.from_pretrained(model, model_path)
            else:
                model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    device_map="auto",
                    trust_remote_code=True
                )
            
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token
            
            model.eval()
            logger.info(f"Model loaded successfully with fallback method on device: {model.device}")
            return True
            
        except Exception as fallback_error:
            logger.error(f"Fallback loading also failed: {str(fallback_error)}")
            return False

def chat_with_model(user_input: str) -> tuple[str, str]:
    """Generate response using the loaded model"""
    global model, tokenizer
    
    if model is None or tokenizer is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    try:
        # Classify input intent
        intent = classify_input(user_input)
        
        # Use RAG for Q&A intent
        if intent == "qna":
            response = rag.rag_infer(user_input, model, tokenizer)
            return response.strip(), intent
        
        # Build appropriate prompt for other intents
        prompt = build_prompt(user_input, intent)
        
        # Tokenize input
        inputs = tokenizer(prompt, return_tensors="pt")
        
        # Move to same device as model
        device = next(model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # Generate response
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=450,
                temperature=0.8,
                top_p=0.95,
                repetition_penalty=1.1,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id
            )
        
        # Decode response
        decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)
        response = decoded.split("<|assistant|>:")[-1].strip()
        
        return response, intent
        
    except Exception as e:
        logger.error(f"Error generating response: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")

@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "message": "Rural Healthcare AI Assistant API",
        "status": "running",
        "model_loaded": model is not None
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    device = str(next(model.parameters()).device) if model else "none"
    return HealthResponse(
        status="healthy",
        model_loaded=model is not None,
        device=device
    )

# Authentication endpoints
@app.post("/token", response_model=TokenResponse)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """User login endpoint"""
    # Find user by mobile number
    user = db.query(DBUser).filter(DBUser.mobile_number == user_data.username).first()
    
    if user and user.password == user_data.password:
        # In production, use proper password hashing
        return TokenResponse(access_token=user.id)
    
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/users/me", response_model=User)
async def get_current_user_info(current_user: DBUser = Depends(get_current_user)):
    """Get current user information"""
    # Convert SQLAlchemy object to Pydantic model
    return User(
        id=str(current_user.id),
        name=str(current_user.name),
        mobile_number=str(current_user.mobile_number),
        village=current_user.village,
        age=current_user.age
    )

@app.post("/debug/register")
async def debug_register(request: dict):
    """Debug endpoint to see what data is being sent"""
    return {
        "received_data": request,
        "message": "Debug endpoint - check the received data format"
    }

@app.post("/users/", response_model=User)
async def register_user(user_data: UserRegister, db: Session = Depends(get_db)):
    """User registration endpoint"""
    # Check if user already exists
    existing_user = db.query(DBUser).filter(DBUser.mobile_number == user_data.mobileNumber).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Calculate age from birthdate if provided
    age = None
    if user_data.birthdate:
        try:
            birth_date = datetime.strptime(user_data.birthdate, "%Y-%m-%d")
            age = (datetime.now() - birth_date).days // 365
        except:
            age = None
    
    # Create new user
    user_id = str(uuid.uuid4())
    db_user = DBUser(
        id=user_id,
        name=user_data.name,
        mobile_number=user_data.mobileNumber,
        password=user_data.password,  # In production, hash the password
        village=user_data.village,
        age=age,
        preferred_language=user_data.preferredLanguage
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return User(
        id=user_id,
        name=user_data.name,
        mobile_number=user_data.mobileNumber,
        village=user_data.village,
        age=age
    )

@app.patch("/users/{user_id}", response_model=User)
async def update_user(user_id: str, updates: dict, current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update user information"""
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Update user data
    for key, value in updates.items():
        if hasattr(current_user, key) and key in ["name", "village", "age"]:
            setattr(current_user, key, value)
    
    db.commit()
    db.refresh(current_user)
    
    return User(
        id=current_user.id,
        name=current_user.name,
        mobile_number=current_user.mobile_number,
        village=current_user.village,
        age=current_user.age
    )

# Chat endpoints
@app.get("/chat/history")
async def get_chat_history(current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get chat history for current user"""
    messages = db.query(DBChatMessage).filter(DBChatMessage.user_id == current_user.id).order_by(DBChatMessage.timestamp).all()
    
    return [
        {
            "text": msg.text,
            "sender": msg.sender,
            "timestamp": msg.timestamp.isoformat(),
            "language": msg.language
        }
        for msg in messages
    ]

@app.post("/chat/", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Main chat endpoint"""
    try:
        if not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Generate response
        response, intent = chat_with_model(request.message)
        
        # Store user message
        user_message = DBChatMessage(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            text=request.message,
            sender="user",
            language="hi",
            intent=intent
        )
        db.add(user_message)
        
        # Store bot response
        bot_message = DBChatMessage(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            text=response,
            sender="bot",
            language="hi",
            intent=intent
        )
        db.add(bot_message)
        
        db.commit()
        
        logger.info(f"Chat request processed - Intent: {intent}, User: {current_user.id}")
        
        return ChatResponse(
            response=response,
            intent=intent
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Medical history endpoints
@app.get("/medical-history")
async def get_medical_history(current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get medical history for current user"""
    records = db.query(DBMedicalRecord).filter(DBMedicalRecord.user_id == current_user.id).order_by(DBMedicalRecord.date.desc()).all()
    
    return [
        {
            "id": record.id,
            "user_id": record.user_id,
            "condition": record.condition,
            "symptoms": record.symptoms,
            "diagnosis": record.diagnosis,
            "treatment": record.treatment,
            "date": record.date.isoformat(),
            "notes": record.notes
        }
        for record in records
    ]

@app.post("/medical-history", response_model=MedicalHistoryRecord)
async def create_medical_record(record: MedicalHistoryRecord, current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create new medical history record"""
    db_record = DBMedicalRecord(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        condition=record.condition,
        symptoms=record.symptoms,
        diagnosis=record.diagnosis,
        treatment=record.treatment,
        date=datetime.fromisoformat(record.date),
        notes=record.notes
    )
    
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    
    return MedicalHistoryRecord(
        id=db_record.id,
        user_id=db_record.user_id,
        condition=db_record.condition,
        symptoms=db_record.symptoms,
        diagnosis=db_record.diagnosis,
        treatment=db_record.treatment,
        date=db_record.date.isoformat(),
        notes=db_record.notes
    )

@app.put("/medical-history/{record_id}", response_model=MedicalHistoryRecord)
async def update_medical_record(record_id: str, record: MedicalHistoryRecord, current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update medical history record"""
    db_record = db.query(DBMedicalRecord).filter(
        DBMedicalRecord.id == record_id,
        DBMedicalRecord.user_id == current_user.id
    ).first()
    
    if not db_record:
        raise HTTPException(status_code=404, detail="Record not found")
    
    # Update fields
    db_record.condition = record.condition
    db_record.symptoms = record.symptoms
    db_record.diagnosis = record.diagnosis
    db_record.treatment = record.treatment
    db_record.date = datetime.fromisoformat(record.date)
    db_record.notes = record.notes
    
    db.commit()
    db.refresh(db_record)
    
    return MedicalHistoryRecord(
        id=db_record.id,
        user_id=db_record.user_id,
        condition=db_record.condition,
        symptoms=db_record.symptoms,
        diagnosis=db_record.diagnosis,
        treatment=db_record.treatment,
        date=db_record.date.isoformat(),
        notes=db_record.notes
    )

@app.delete("/medical-history/{record_id}")
async def delete_medical_record(record_id: str, current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete medical history record"""
    db_record = db.query(DBMedicalRecord).filter(
        DBMedicalRecord.id == record_id,
        DBMedicalRecord.user_id == current_user.id
    ).first()
    
    if not db_record:
        raise HTTPException(status_code=404, detail="Record not found")
    
    db.delete(db_record)
    db.commit()
    
    return {"message": "Record deleted successfully"}

@app.post("/reload-model")
async def reload_model():
    """Reload the model (useful for updates)"""
    try:
        success = load_model()
        if success:
            return {"message": "Model reloaded successfully", "status": "success"}
        else:
            raise HTTPException(status_code=500, detail="Failed to reload model")
    except Exception as e:
        logger.error(f"Error reloading model: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error reloading model: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    
    # Load model before starting server
    if load_model():
        logger.info("Model loaded successfully, starting server...")
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # Set to True for development
            log_level="info"
        )
    else:
        logger.error("Failed to load model, exiting...")
