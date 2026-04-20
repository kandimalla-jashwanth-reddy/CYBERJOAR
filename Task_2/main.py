from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from telemetry_engine import TelemetryEngine

app = FastAPI(title="LoRa Telemetry Reconstruction - Full Implementation")
engine = TelemetryEngine()

class TelemetryPacket(BaseModel):
    node_id: str
    payload: str

@app.post("/process")
async def process_packet(packet: TelemetryPacket):
    try:
        return engine.process(packet.node_id, packet.payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {
        "status": "operational",
        "active_nodes": list(engine.nodes.keys())
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
