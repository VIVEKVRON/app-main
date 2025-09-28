from fastapi import FastAPI, APIRouter, File, UploadFile, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import base64
import io
from PIL import Image
import google.generativeai as genai
from PIL import Image
import io
import json
from contextlib import asynccontextmanager

INR_EXCHANGE_RATE = 83.5

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Gemini integration setup
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# Recycle value database (current market prices in USD per kg)
RECYCLE_VALUES = {
    "iron": {"value": 0.15, "description": "Ferrous metal, highly recyclable"},
    "steel": {"value": 0.18, "description": "High-grade steel, excellent for recycling"},
    "aluminum": {"value": 1.85, "description": "Lightweight metal, high recycling value"},
    "copper": {"value": 9.50, "description": "Premium metal, very valuable for recycling"},
    "brass": {"value": 6.20, "description": "Copper alloy, good recycling value"},
    "nickel": {"value": 18.00, "description": "High-value metal, specialized recycling"},
    "pvc": {"value": 0.85, "description": "Plastic polymer, moderate recycling value"},
    "pet": {"value": 1.20, "description": "Plastic bottles, widely recyclable"},
    "hdpe": {"value": 1.10, "description": "High-density plastic, good recyclability"},
    "ldpe": {"value": 0.90, "description": "Low-density plastic, moderate value"},
    "pp": {"value": 1.00, "description": "Polypropylene plastic, recyclable"},
    "ps": {"value": 0.70, "description": "Polystyrene plastic, limited recyclability"},
    "paper": {"value": 0.12, "description": "Mixed paper, basic recycling value"},
    "cardboard": {"value": 0.18, "description": "Corrugated cardboard, good recyclability"},
    "glass": {"value": 0.08, "description": "Glass containers, infinitely recyclable"},
    "electronics": {"value": 2.50, "description": "E-waste, contains valuable metals"},
    "lead": {"value": 2.20, "description": "Heavy metal, hazardous but valuable"},
    "zinc": {"value": 2.80, "description": "Galvanizing metal, recyclable"},
    "tin": {"value": 22.00, "description": "Premium metal, high recycling value"},
    "stainless_steel": {"value": 1.50, "description": "Corrosion-resistant steel alloy"}
}

# Define Models
class WasteClassification(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    material_type: str
    confidence: float
    recycle_value: float
    description: str
    recommendations: List[str]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WasteClassificationCreate(BaseModel):
    material_type: str
    confidence: float
    recycle_value: float
    description: str
    recommendations: List[str]

class ClassificationResponse(BaseModel):
    success: bool
    classification: Optional[WasteClassification] = None
    error: Optional[str] = None

async def classify_waste_with_gemini(image_data: bytes) -> dict:
    """Classify waste using the official Google AI SDK for Gemini."""
    try:
        # Configure the API key
        genai.configure(api_key=GEMINI_API_KEY) # Assumes EMERGENT_LLM_KEY holds your Gemini API key

        # Set up the model with JSON output enforcement
        generation_config = {
            "temperature": 0.2,
            "top_p": 1,
            "top_k": 1,
            "max_output_tokens": 2048,
            "response_mime_type": "application/json", # This ensures the output is always valid JSON
        }

        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash", # Using the latest flash model
            generation_config=generation_config,
        )

        # Prepare the image and the prompt
        image_part = Image.open(io.BytesIO(image_data))
        
        system_prompt = """You are an expert waste classification AI specializing in identifying recyclable materials from an image. 
        Focus on these categories:
        - Metals: iron, steel, aluminum, copper, brass, nickel, lead, zinc, tin, stainless_steel
        - Plastics: pvc, pet, hdpe, ldpe, pp, ps
        - Paper: paper, cardboard
        - Glass: glass
        - Electronics: electronics
        
        Respond in this exact JSON format:
        {
          "material_type": "specific_material_name",
          "confidence": 0.95,
          "reasoning": "Detailed explanation of identification",
          "recommendations": ["sorting_tip_1", "sorting_tip_2", "recycling_tip"]
        }
        """
        
        # Send the request to the model
        response = model.generate_content([system_prompt, image_part])
        
        # Parse the JSON response
        classification_data = json.loads(response.text)
        
        # Get material info and recycle value
        material_type = classification_data.get('material_type', 'unknown').lower()
        recycle_info = RECYCLE_VALUES.get(material_type, {"value": 0.05, "description": "General recyclable material"})
        
        recycle_value_inr = recycle_info["value"] * INR_EXCHANGE_RATE
        
        return {
            "material_type": material_type,
            "confidence": float(classification_data.get('confidence', 0.0)),
            "recycle_value": recycle_value_inr,  # Now returns INR value
            "description": f"{classification_data.get('reasoning', '')}. {recycle_info['description']}",
            "recommendations": classification_data.get('recommendations', [])
        }
        
    except Exception as e:
        logging.error(f"Gemini classification error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Classification failed: {str(e)}")

@api_router.get("/")
async def root():
    return {"message": "EcoSort API - Waste Classification System"}

@api_router.post("/classify", response_model=ClassificationResponse)
async def classify_waste(file: UploadFile = File(...)):
    """Classify uploaded waste image"""
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Read image data
        image_data = await file.read()
        
        # Validate image size (max 10MB)
        if len(image_data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Image too large (max 10MB)")
        
        # Classify with Gemini
        classification_result = await classify_waste_with_gemini(image_data)
        
        # Create classification object
        classification = WasteClassification(**classification_result)
        
        # Save to database
        classification_dict = classification.dict()
        classification_dict['timestamp'] = classification_dict['timestamp'].isoformat()
        await db.classifications.insert_one(classification_dict)
        
        return ClassificationResponse(success=True, classification=classification)
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Classification error: {str(e)}")
        return ClassificationResponse(success=False, error=str(e))

@api_router.get("/classifications", response_model=List[WasteClassification])
async def get_classifications():
    """Get all classification history"""
    try:
        classifications = await db.classifications.find().sort("timestamp", -1).limit(50).to_list(50)
        
        # Parse timestamps
        for classification in classifications:
            if isinstance(classification.get('timestamp'), str):
                classification['timestamp'] = datetime.fromisoformat(classification['timestamp'].replace('Z', '+00:00'))
        
        return [WasteClassification(**classification) for classification in classifications]
    except Exception as e:
        logging.error(f"Get classifications error: {str(e)}")
        return []

@api_router.get("/recycle-values")
async def get_recycle_values():
    """Get current recycle values for all materials, converted to INR."""
    converted_values = {
        key: {
            "value": value["value"] * INR_EXCHANGE_RATE,
            "description": value["description"]
        }
        for key, value in RECYCLE_VALUES.items()
    }
    return {
        "values": converted_values,
        "currency": "INR",  # Change currency to INR
        "unit": "per_kg",
        "last_updated": datetime.now(timezone.utc).isoformat()
    }

@api_router.delete("/classifications/{classification_id}")
async def delete_classification(classification_id: str):
    """Delete a specific classification"""
    try:
        result = await db.classifications.delete_one({"id": classification_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Classification not found")
        return {"success": True, "message": "Classification deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Delete classification error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Include the router in the main app
app.include_router(api_router)

# Correctly add the CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the lifespan event handler to the existing app instance
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    client.close()

app.router.lifespan_context = lifespan