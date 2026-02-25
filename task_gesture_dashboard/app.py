from flask import Flask, render_template, jsonify, request
import sqlite3
import subprocess
import os

app = Flask(__name__)
DB_NAME = "tasks.db"
CAMERA_RUNNING = False  # Prevent multiple instances

# Initialize DB
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            deadline TEXT,
            status TEXT DEFAULT 'pending'
        )
    """)
    conn.commit()
    conn.close()

init_db()

# API: Add task
@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_json(force=True)
    title = data.get("title")
    description = data.get("description", "")
    deadline = data.get("deadline", "")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (title, description, deadline) VALUES (?, ?, ?)",
        (title, description, deadline)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Task added"}), 201

# API: Get tasks
@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, description, deadline, status FROM tasks")
    rows = cursor.fetchall()
    conn.close()
    tasks = [
        {"id": r[0], "title": r[1], "description": r[2], "deadline": r[3], "status": r[4]}
        for r in rows
    ]
    return jsonify(tasks)

# API: Complete task
@app.route("/api/tasks/<int:task_id>/complete", methods=["POST"])
def complete_task(task_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE tasks SET status='completed' WHERE id=?", (task_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Task marked as completed"})

# API: Delete task
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Task deleted"})

# Dashboard
@app.route("/")
def dashboard():
    return render_template("dashboard.html")

# Start camera on button click
@app.route("/start_camera", methods=["POST"])
def start_camera():
    global CAMERA_RUNNING
    if CAMERA_RUNNING:
        return jsonify({"message": "Camera already running!"})
    try:
        script_path = os.path.join(os.getcwd(), "gesture_detector.py")
        subprocess.Popen(["python", script_path])
        CAMERA_RUNNING = True
        return jsonify({"message": "Camera started!"})
    except Exception as e:
        return jsonify({"message": f"Failed to start camera: {e}"}), 500

if __name__ == "__main__":
    app.run(debug=True)