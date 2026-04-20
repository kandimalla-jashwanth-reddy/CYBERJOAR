import os
import json
import uuid
import pandas as pd
from typing import List, Optional, Dict
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Strategic Fusion Dashboard - Full Implementation")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class IntelligenceNode(BaseModel):
    id: str
    source: str
    type: str
    latitude: float
    longitude: float
    metadata: Dict
    image_url: Optional[str] = None
    reliability: float = 1.0

class MockIntelligenceSource:
    @staticmethod
    def fetch_osint_mongodb() -> List[Dict]:
        return [
            {
                "id": f"osint-{uuid.uuid4().hex[:8]}",
                "source": "MongoDB",
                "type": "OSINT",
                "latitude": 34.0522,
                "longitude": -118.2437,
                "metadata": {
                    "title": "Social Media Activity Zone",
                    "intensity": "High"
                },
                "reliability": 0.85
            }
        ]

    @staticmethod
    def fetch_imint_s3() -> List[Dict]:
        return [
            {
                "id": f"imint-{uuid.uuid4().hex[:8]}",
                "source": "AWS S3",
                "type": "IMINT",
                "latitude": 34.0550,
                "longitude": -118.2480,
                "metadata": {
                    "sensor": "Orbital-X1",
                    "altitude": "450km"
                },
                "image_url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=1000&auto=format&fit=crop",
                "reliability": 0.95
            }
        ]

intelligence_storage: List[IntelligenceNode] = []

@app.on_event("startup")
async def load_initial_data():
    sources = MockIntelligenceSource()
    for data in sources.fetch_osint_mongodb() + sources.fetch_imint_s3():
        intelligence_storage.append(IntelligenceNode(**data))

@app.post("/ingest/manual", response_model=List[IntelligenceNode])
async def manual_ingestion(file: UploadFile = File(...)):
    name = file.filename.lower()
    bits = await file.read()
    added = []
    if name.endswith('.json'):
        raw = json.loads(bits)
        entries = raw if isinstance(raw, list) else [raw]
        for e in entries:
            node = IntelligenceNode(
                id=f"human-{uuid.uuid4().hex[:8]}",
                source="Field Report",
                type="HUMINT",
                latitude=e.get("lat", 0),
                longitude=e.get("lon", 0),
                metadata=e.get("metadata", {
                    "notes": "Manual Entry"
                }),
                reliability=0.7
            )
            added.append(node)
    elif name.endswith('.csv'):
        from io import StringIO
        df = pd.read_csv(StringIO(bits.decode('utf-8')))
        for _, row in df.iterrows():
            added.append(IntelligenceNode(
                id=f"human-{uuid.uuid4().hex[:8]}",
                source="Spreadsheet",
                type="HUMINT",
                latitude=row.get("latitude", 0),
                longitude=row.get("longitude", 0),
                metadata=row.to_dict()
            ))
    elif name.endswith(('.jpg', '.jpeg', '.png')):
        os.makedirs("uploads", exist_ok=True)
        with open(f"uploads/{name}", "wb") as f:
            f.write(bits)
        added.append(IntelligenceNode(
            id=f"imint-{uuid.uuid4().hex[:8]}",
            source="Manual Upload",
            type="IMINT",
            latitude=34.0530,
            longitude=-118.2420,
            metadata={
                "filename": name
            },
            image_url=f"/static/{name}"
        ))
    intelligence_storage.extend(added)
    return added

@app.get("/map/nodes", response_model=List[IntelligenceNode])
async def get_nodes():
    return intelligence_storage

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
