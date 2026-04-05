"""
WasteSmart Karnataka — FastAPI Backend
"""
import json
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from waste_analyzer import analyze_waste, DISTRICTS

app = FastAPI(title="WasteSmart Karnataka API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "WasteSmart Karnataka"}


@app.get("/api/districts")
async def get_districts():
    return DISTRICTS


@app.post("/api/analyze")
async def analyze(
    image: UploadFile = File(...),
    district: str = Form("bengaluru-urban"),
    language: str = Form("en"),
):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image file.")

    image_bytes = await image.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large. Max 10MB.")

    result = await analyze_waste(
        image_bytes=image_bytes,
        mime_type=image.content_type,
        district_id=district,
        language=language,
    )
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
