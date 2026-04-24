from firebase_admin import firestore
import firebase_admin
from firebase_admin import credentials
import os

# Load credentials
firebase_path = r"C:\Users\Yakshini M\OneDrive\Documents\Desktop\Laundary\serviceAccountKey.json"
cred = credentials.Certificate(firebase_path)
firebase_admin.initialize_app(cred)
db = firestore.client()

# Initialize 8 machines: 4 washers, 4 dryers
machines = [
    {"id": "Washer-1", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Washer-2", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Washer-3", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Washer-4", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Dryer-1", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Dryer-2", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Dryer-3", "status": "available", "timer": 0, "booked_by": "", "queue": []},
    {"id": "Dryer-4", "status": "available", "timer": 0, "booked_by": "", "queue": []},
]

for m in machines:
    db.collection("machines").document(m["id"]).set(m)

print("✅ 8 machines initialized!")
