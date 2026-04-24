from flask import Flask, jsonify, render_template, request, session, redirect
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
import threading
import time
import os
# import smtplib  # Python 3.14 compatibility
# from email.mime.text import MimeText
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, template_folder="templates")
CORS(app)

# 🔐 Secret key
app.secret_key = "secret123"

# 🔥 Firebase setup (FIXED PATH)
firebase_path = r"C:\Users\Yakshini M\OneDrive\Documents\Desktop\Laundary\serviceAccountKey.json"

if not os.path.exists(firebase_path):
    print("❌ ERROR: Firebase key file NOT FOUND")
    print("👉 Check path:", firebase_path)
else:
    print("✅ Firebase key found")

cred = credentials.Certificate(firebase_path)
firebase_admin.initialize_app(cred)
db = firestore.client()


# 🏠 HOME
@app.route("/")
def home():
    return render_template("login.html")


# 🔐 LOGIN PAGE
@app.route("/login-page")
def login_page():
    return render_template("login.html")


# 🧺 DASHBOARD
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login-page")
    return render_template("dashboard.html")


# 📊 ANALYTICS PAGE
@app.route("/analytics-page")
def analytics_page():
    if "user" not in session:
        return redirect("/login-page")
    return render_template("analytics.html")


# 🔐 REGISTER
@app.route("/register", methods=["POST"])
def register():
    data = request.json

    if not data.get("username") or not data.get("password"):
        return {"error": "Username and password required"}, 400

    hashed_pw = generate_password_hash(data["password"])
    db.collection("users").document(data["username"]).set({
        "password": hashed_pw
    })

    return {"message": "Registered"}


# 🔐 LOGIN
@app.route("/login", methods=["POST"])
def login():
    data = request.json

    user = db.collection("users").document(data["username"]).get()

    if user.exists and check_password_hash(user.to_dict()["password"], data["password"]):
        session["user"] = data["username"]
        return {"message": "Login success"}
    else:
        return {"error": "Invalid credentials"}, 401


# 🔐 LOGOUT
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login-page")


# 🏥 HEALTH CHECK
@app.route("/health")
def health():
    return {"status": "healthy", "user": session.get("user", "guest")}


# 🔧 INIT MACHINES
@app.route("/init-machines", methods=["POST"])
def init_machines():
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
    return {"message": "Machines initialized"}


# 📊 ANALYTICS
@app.route("/analytics")
def analytics():
    bookings_ref = db.collection("history").stream()

    total = 0
    machine_count = {}
    hour_count = {}

    for doc in bookings_ref:
        data = doc.to_dict()

        if data.get("status") == "booked":
            total += 1

            machine = data.get("machine_id")
            if machine:
                machine_count[machine] = machine_count.get(machine, 0) + 1

            time_str = data.get("time")
            if time_str:
                try:
                    hour = time_str.split(" ")[1].split(":")[0]
                    hour_count[hour] = hour_count.get(hour, 0) + 1
                except:
                    pass

    most_used = max(machine_count, key=machine_count.get) if machine_count else "None"
    peak_hour = max(hour_count, key=hour_count.get) if hour_count else "None"

    usage_percent = {}
    for m in machine_count:
        usage_percent[m] = round((machine_count[m] / total) * 100, 2) if total > 0 else 0

    return jsonify({
        "total_bookings": total,
        "machine_usage": machine_count,
        "most_used_machine": most_used,
        "peak_hour": peak_hour,
        "usage_percentage": usage_percent,

    })


# 🔄 AUTO RESET WITH QUEUE
def send_email(to_email, subject, body):
    print(f"📧 Email notification: {subject} to {to_email}")

def auto_reset(machine_id, delay):
    time.sleep(delay)

    machine_ref = db.collection("machines").document(machine_id)
    machine = machine_ref.get().to_dict()

    queue = machine.get("queue", [])

    if queue:
        next_user = queue.pop(0)
        machine_ref.update({
            "status": "booked",
            "booked_by": next_user,
            "queue": queue,
            "timer": 300
        })
        send_email("user@example.com", f"Your laundry machine {machine_id} is ready!", "Come collect your clothes")
        threading.Thread(target=auto_reset, args=(machine_id, 300)).start()
    else:
        machine_ref.update({
            "status": "available",
            "timer": 0,
            "booked_by": ""
        })
        db.collection("history").add({
            "machine_id": machine_id,
            "status": "available",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })


# 📦 GET MACHINES
@app.route("/machines")
def get_machines():
    if "user" not in session:
        return redirect("/login-page")

    machines_ref = db.collection("machines").stream()
    machines = []

    for doc in machines_ref:
        data = doc.to_dict()
        data["id"] = doc.id
        machines.append(data)

    return jsonify(machines)


# 🧺 DIRECT BOOK MACHINE
@app.route("/book/<machine_id>", methods=["POST"])
def book_machine(machine_id):
    if "user" not in session:
        return {"error": "Login required"}, 401

    data = request.json
    minutes = int(data.get("minutes", 10))
    timer = minutes * 60
    user = session.get("user")

    machine_ref = db.collection("machines").document(machine_id)
    machine = machine_ref.get().to_dict()

    if machine.get("status") == "available":
        machine_ref.update({
            "status": "booked",
            "timer": timer,
            "booked_by": user
        })

        db.collection("history").add({
            "machine_id": machine_id,
            "status": "booked",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "booked_by": user,
            "timer": timer
        })

        threading.Thread(target=auto_reset, args=(machine_id, timer)).start()

        return {"message": f"{machine_id} booked successfully!"}

    return {"error": "Machine no longer available"}, 400


# 🔄 RESET
@app.route("/reset/<machine_id>", methods=["POST"])
def reset(machine_id):
    if "user" not in session:
        return {"error": "Login required"}, 401

    # Check if user owns the machine or is admin
    machine_ref = db.collection("machines").document(machine_id)
    machine = machine_ref.get().to_dict()
    user = session.get("user")
    
    if machine.get("booked_by") == user or user == "admin":
        machine_ref.update({
            "status": "available",
            "timer": 0,
            "booked_by": "",
            "queue": []
        })

        db.collection("history").add({
            "machine_id": machine_id,
            "status": "available",
            "action": "reset",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "reset_by": user
        })

        # Kill timer thread if running
        print(f"Machine {machine_id} reset by {user}")
        return jsonify({"message": f"{machine_id} reset successfully!"})
    else:
        return jsonify({"error": "Can only reset your own machine"}), 403


# 📜 HISTORY
@app.route("/history", methods=["GET"])
def get_history():
    if "user" not in session:
        return redirect("/login-page")

    history_ref = db.collection("history").stream()
    history_list = []

    for doc in history_ref:
        data = doc.to_dict()
        history_list.append({
            "machine_id": data.get("machine_id"),
            "status": data.get("status"),
            "time": data.get("time"),
            "timer": data.get("timer", 0),
            "booked_by": data.get("booked_by", "Guest")
        })

    return jsonify(history_list)


# 🗑️ CLEAR ALL BOOKING HISTORY
@app.route("/clear-history", methods=["POST"])
def clear_history():
    if "user" not in session:
        return {"error": "Login required"}, 401

    history_ref = db.collection("history").stream()
    batch = db.batch()
    count = 0

    for doc in history_ref:
        batch.delete(doc.reference)
        count += 1
        if count == 500:
            batch.commit()
            batch = db.batch()
            count = 0

    if count > 0:
        batch.commit()

    return {"message": "All booking history deleted successfully"}





# 🚀 RUN
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
