from flask import Flask, render_template, request, redirect, url_for, send_from_directory
import sqlite3
import os
from datetime import datetime

# Point to the parent root folder ('..') where index.html, admin.html, and aura1.jpg live
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

app = Flask(__name__, template_folder=BASE_DIR, static_folder=BASE_DIR, static_url_path='/static')

# Use /tmp on Vercel because the main project folder is read-only
if os.environ.get("VERCEL"):
    DB_NAME = "/tmp/cab_bookings.db"
else:
    DB_NAME = os.path.join(BASE_DIR, "cab_bookings.db")

CAB_RATES = {
    "Mini": 12,
    "Sedan": 16,
    "SUV": 22
}

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                pickup TEXT NOT NULL,
                dropoff TEXT NOT NULL,
                cab_type TEXT NOT NULL,
                distance_km REAL NOT NULL,
                fare REAL NOT NULL,
                ride_date TEXT NOT NULL,
                status TEXT DEFAULT 'Confirmed',
                created_at TEXT NOT NULL
            )
        ''')
        conn.commit()

init_db()

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory(BASE_DIR, filename)

@app.route('/', methods=['GET', 'POST'])
def index():
    init_db()
    booking_success = None
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        pickup = request.form['pickup']
        dropoff = request.form['dropoff']
        cab_type = request.form['cab_type']
        distance = float(request.form['distance'])
        
        pickup_date = request.form['pickup_date']
        pickup_time = request.form['pickup_time']
        ride_date = f"{pickup_date} at {pickup_time}"

        rate = CAB_RATES.get(cab_type, 15)
        fare = max(50.0, round(distance * rate, 2))
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO bookings (customer_name, phone, pickup, dropoff, cab_type, distance_km, fare, ride_date, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, phone, pickup, dropoff, cab_type, distance, fare, ride_date, created_at))
            booking_id = cursor.lastrowid
            conn.commit()

        booking_success = {
            "id": booking_id,
            "name": name,
            "pickup": pickup,
            "dropoff": dropoff,
            "cab_type": cab_type,
            "fare": fare,
            "ride_date": ride_date
        }

    return render_template('index.html', booking=booking_success)

@app.route('/admin')
def admin():
    init_db()
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM bookings ORDER BY id DESC")
        all_bookings = cursor.fetchall()
    return render_template('admin.html', bookings=all_bookings)

@app.route('/update_status/<int:booking_id>/<new_status>')
def update_status(booking_id, new_status):
    init_db()
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE bookings SET status = ? WHERE id = ?", (new_status, booking_id))
        conn.commit()
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(debug=True)

