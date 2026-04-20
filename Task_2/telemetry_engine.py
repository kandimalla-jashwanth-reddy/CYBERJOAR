import json
import numpy as np
import re
from datetime import datetime
from typing import Dict, Optional, List

class KalmanFilter:
    def __init__(self, dt=1.0):
        self.X = np.zeros((4, 1))
        self.P = np.eye(4) * 500
        self.F = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]])
        self.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]])
        self.R = np.eye(2) * 1e-4
        self.Q = np.eye(4) * 1e-3

    def predict(self):
        self.X = np.dot(self.F, self.X)
        self.P = np.dot(np.dot(self.F, self.P), self.F.T) + self.Q
        return self.X[:2]

    def update(self, z):
        z = np.array(z).reshape(2, 1)
        y = z - np.dot(self.H, self.X)
        s = np.dot(self.H, np.dot(self.P, self.H.T)) + self.R
        k = np.dot(self.P, np.dot(self.H.T, np.linalg.inv(s)))
        self.X = self.X + np.dot(k, y)
        self.P = self.P - np.dot(k, np.dot(self.H, self.P))

class TelemetryEngine:
    def __init__(self):
        self.nodes = {}

    def parse_nmea(self, sentence: str) -> Optional[Dict]:
        try:
            if "$GPGGA" in sentence:
                parts = sentence.split(',')
                lat_raw = parts[2]
                lat_dir = parts[3]
                lon_raw = parts[4]
                lon_dir = parts[5]
                
                def to_dec(raw, dir):
                    deg = float(raw[:2])
                    minutes = float(raw[2:])
                    dec = deg + (minutes / 60)
                    return dec if dir in ['N', 'E'] else -dec
                
                return {
                    "lat": to_dec(lat_raw, lat_dir),
                    "lon": to_dec(lon_raw, lon_dir)
                }
        except: return None
        return None

    def heal_json(self, fragment: str) -> str:
        fragment = fragment.strip()
        if not fragment.startswith("{"): return fragment
        
        open_braces = fragment.count("{")
        close_braces = fragment.count("}")
        
        if open_braces > close_braces:
            if fragment.endswith(","): fragment = fragment[:-1]
            if ":" in fragment.split(",")[-1] and not fragment.split(",")[-1].split(":")[-1].strip():
                fragment = ",".join(fragment.split(",")[:-1])
            fragment += "}" * (open_braces - close_braces)
        return fragment

    def process(self, node_id: str, raw: str) -> Dict:
        if node_id not in self.nodes:
            self.nodes[node_id] = {
                "kf": KalmanFilter(),
                "last": None,
                "state": "init"
            }
        
        node = self.nodes[node_id]
        data = None
        verified = True

        if raw.startswith("$"):
            data = self.parse_nmea(raw)
            if not data: verified = False
        else:
            healed = self.heal_json(raw)
            try:
                data = json.loads(healed)
                if healed != raw: verified = False
            except:
                verified = False

        if verified and data:
            node["kf"].update([data["lat"], data["lon"]])
            pos = [data["lat"], data["lon"]]
            node["state"] = "active"
        else:
            pos_pred = node["kf"].predict()
            pos = [float(pos_pred[0][0]), float(pos_pred[1][0])]
            node["state"] = "estimated"

        return {
            "node_id": node_id,
            "latitude": pos[0],
            "longitude": pos[1],
            "status": node["state"],
            "timestamp": datetime.utcnow().isoformat()
        }
