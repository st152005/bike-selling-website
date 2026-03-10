from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import hashlib
import os
import uuid
from flask_cors import CORS
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder="public")
CORS(app)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

def get_db():
    con = sqlite3.connect("users.db")
    con.row_factory = sqlite3.Row 
    return con


with get_db() as con:
    con.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS bikes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        brand TEXT,
        price TEXT,
        phone TEXT,
        description TEXT,
        image TEXT
    )
    """)


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


@app.route('/uploads/<path:filename>')
def serve_image(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/signup", methods=["POST"])
def signup():
    data = request.json

    try:
        with get_db() as con:
            con.execute(
                "INSERT INTO users(username,email,password) VALUES(?,?,?)",
                (data["username"], data["email"], hash_password(data["password"]))
            )
        return jsonify({"success": True, "message": "Signup Successful 🎉"})

    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Email already exists"})


@app.route("/login", methods=["POST"])
def login():
    data = request.json

    with get_db() as con:
        user = con.execute(
            "SELECT * FROM users WHERE email=?",
            (data["email"],)
        ).fetchone()

    if not user:
        return jsonify({"success": False, "message": "User not found"})

    if hash_password(data["password"]) == user["password"]:
        return jsonify({
            "success": True,
            "message": "Login Success ✔",
            "username": user["username"]
        })

    return jsonify({"success": False, "message": "Wrong password"})


@app.route("/sell", methods=["POST"])
def sell_bike():
    try:
        name = request.form.get("name")
        brand = request.form.get("brand")
        price = request.form.get("price")
        phone = request.form.get("phone")
        desc = request.form.get("desc", "")
        image = request.files.get("image")

        if not all([name, brand, price, phone, image]):
            return jsonify({"success": False, "message": "All fields required"})

        if not os.path.exists(app.config["UPLOAD_FOLDER"]):
            os.makedirs(app.config["UPLOAD_FOLDER"])

        filename = str(uuid.uuid4()) + "_" + secure_filename(image.filename)
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        image.save(image_path)

        with get_db() as con:
            con.execute(
                "INSERT INTO bikes(name, brand, price, phone, description, image) VALUES (?,?,?,?,?,?)",
                (name, brand, price, phone, desc, filename)
            )

        return jsonify({"success": True, "message": "Bike posted successfully!"})

    except Exception as e:
        print("SELL ERROR:", e)
        return jsonify({"success": False, "message": "Server error ❌"})


@app.route("/delete/<int:bike_id>", methods=["DELETE"])
def delete_bike(bike_id):
    try:
        with get_db() as con:
            bike = con.execute(
                "SELECT image FROM bikes WHERE id=?",
                (bike_id,)
            ).fetchone()

            if not bike:
                return jsonify({"success": False, "message": "Bike not found"})

            image_name = bike["image"]

            if image_name:
                image_path = os.path.join(app.config["UPLOAD_FOLDER"], image_name)
                if os.path.exists(image_path):
                    os.remove(image_path)

            con.execute("DELETE FROM bikes WHERE id=?", (bike_id,))

        return jsonify({"success": True, "message": "Bike deleted successfully ✔"})

    except Exception as e:
        print("DELETE ERROR:", e)
        return jsonify({"success": False, "message": "Server error ❌"})


@app.route("/bikes", methods=["GET"])
def get_bikes():
    try:
        with get_db() as con:
            bikes = con.execute("SELECT * FROM bikes").fetchall()
            bike_list = [dict(b) for b in bikes]

        return jsonify(bike_list)

    except Exception as e:
        print("BIKES ERROR:", e)
        return jsonify([])
    
@app.route("/search", methods=["GET"])
def search_bikes():

    brand = request.args.get("brand", "").lower()

    if brand == "":
        return jsonify([])

    with get_db() as con:
        bikes = con.execute(
            "SELECT * FROM bikes WHERE LOWER(brand) LIKE ?",
            ('%' + brand + '%',)
        ).fetchall()

    return jsonify([dict(b) for b in bikes])

@app.route("/")
def home():
    return send_from_directory("public", "index.html")


if __name__ == "__main__":
    app.run(debug=True)