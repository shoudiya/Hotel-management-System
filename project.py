import sqlite3
from flask import Flask, request, redirect, url_for, render_template_string, flash, g

app = Flask(__name__)
app.secret_key = "hotel-management-secret"
DB_NAME = "hotel.db"


# ---------------- DATABASE ----------------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_NAME)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_no TEXT UNIQUE NOT NULL,
                room_type TEXT NOT NULL,
                price REAL NOT NULL,
                status TEXT DEFAULT 'Available'
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer TEXT NOT NULL,
                phone TEXT NOT NULL,
                room_id INTEGER NOT NULL,
                days INTEGER NOT NULL,
                total REAL NOT NULL,
                status TEXT DEFAULT 'Booked',
                FOREIGN KEY (room_id) REFERENCES rooms(id)
            )
        """)
        db.commit()

        count = db.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]

        if count == 0:
            db.executemany("""
                INSERT INTO rooms (room_no, room_type, price)
                VALUES (?, ?, ?)
            """, [
                ("101", "Single", 2000),
                ("102", "Double", 3500),
                ("103", "Deluxe", 5000),
                ("104", "VIP", 7000)
            ])
            db.commit()


# ---------------- HTML TEMPLATE ----------------
PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>




    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Hotel Management System</title>
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #f1f5f9;
            color: #1e293b;
        }
        header {
            background: #12304a;
            color: white;
            padding: 22px;
            text-align: center;
        }
        nav {
            background: #1e4968;
            padding: 14px;
            text-align: center;
        }
        nav a {
            color: white;
            text-decoration: none;
            margin: 0 12px;
            font-weight: bold;
        }
        .container {
            max-width: 1100px;
            margin: 28px auto;
            padding: 0 18px;
        }
        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 18px;
        }
        .card, .panel {
            background: white;
            padding: 22px;
            border-radius: 10px;
            box-shadow: 0 3px 12px #00000010;
            margin-bottom: 20px;
        }
        .card h3 { color: #64748b; margin-top: 0; }
        .number { font-size: 30px; font-weight: bold; color: #167d9a; }
        h2 { margin-top: 0; }
        input, select {
            width: 100%;
            padding: 11px;
            margin: 7px 0 15px;
            border: 1px solid #cbd5e1;
            border-radius: 5px;
        }
        button, .btn {
            background: #167d9a;
            color: white;
            border: none;
            padding: 10px 15px;
            border-radius: 5px;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }
        .danger { background: #dc3545; }
        .success { background: #198754; }
        table {
            width: 100%;
            border-collapse: collapse;
            background: white;
        }
        th, td {
            padding: 12px;
            border-bottom: 1px solid #e2e8f0;
            text-align: left;
        }
        th { background: #e2e8f0; }
        .message {
            padding: 12px;
            background: #dcfce7;
            border-radius: 5px;
            margin-bottom: 15px;
        }
        .table-wrap { overflow-x: auto; }
        footer {
            text-align: center;
            padding: 20px;
            color: #64748b;
        }
    </style>
</head>
<body>
<header>
    <h1>Hotel Management System</h1>
    <p>Manage rooms, customers and bookings</p>
</header>

<nav>
    <a href="/">Dashboard</a>
    <a href="/rooms">Rooms</a>
    <a href="/bookings">Bookings</a>
    <a href="/book">New Booking</a>
</nav>

<div class="container">
    {% with messages = get_flashed_messages() %}
      {% for message in messages %}
        <div class="message">{{ message }}</div>
      {% endfor %}
    {% endwith %}

    {{ content|safe }}
</div>

<footer>Hotel Management System | Python + Flask + SQLite</footer>
</body>
</html>
"""


def page(content, **data):
    return render_template_string(PAGE, content=render_template_string(
        content, **data
    ))


# ---------------- DASHBOARD ----------------
@app.route("/")
def dashboard():
    with get_db() as db:
        total_rooms = db.execute(
            "SELECT COUNT(*) FROM rooms"
        ).fetchone()[0]

        available_rooms = db.execute(
            "SELECT COUNT(*) FROM rooms WHERE status='Available'"
        ).fetchone()[0]

        total_bookings = db.execute(
            "SELECT COUNT(*) FROM bookings"
        ).fetchone()[0]

        revenue = db.execute(
            "SELECT COALESCE(SUM(total), 0) FROM bookings "
            "WHERE status='Checked Out'"
        ).fetchone()[0]

    content = """
    <h2>Dashboard</h2>
    <div class="cards">
        <div class="card">
            <h3>Total Rooms</h3>
            <div class="number">{{ total_rooms }}</div>
        </div>
        <div class="card">
            <h3>Available Rooms</h3>
            <div class="number">{{ available_rooms }}</div>
        </div>
        <div class="card">
            <h3>Total Bookings</h3>
            <div class="number">{{ total_bookings }}</div>
        </div>
        <div class="card">
            <h3>Revenue</h3>
            <div class="number">{{ "%.0f"|format(revenue) }}</div>
            <p>BDT</p>
        </div>
    </div>
    <div class="panel">
        <h2>Welcome!</h2>
        <p>Use the navigation menu to manage rooms and customer bookings.</p>
        <a class="btn" href="/book">Create a Booking</a>
    </div>
    """
    return page(content, total_rooms=total_rooms,
                available_rooms=available_rooms,
                total_bookings=total_bookings, revenue=revenue)


# ---------------- ROOMS ----------------
@app.route("/rooms", methods=["GET", "POST"])
def rooms():
    if request.method == "POST":
        room_no = request.form.get("room_no", "").strip()
        room_type = request.form.get("room_type", "")
        price = request.form.get("price", "")

        try:
            if not room_no:
                raise ValueError("Enter a room number.")

            price = float(price)
            if price <= 0:
                raise ValueError("Price must be greater than zero.")

            with get_db() as db:
                db.execute("""
                    INSERT INTO rooms (room_no, room_type, price)
                    VALUES (?, ?, ?)
                """, (room_no, room_type, price))

            flash("Room added successfully!")

        except ValueError as error:
            flash(str(error))
        except sqlite3.IntegrityError:
            flash("This room number already exists.")

        return redirect(url_for("rooms"))

    with get_db() as db:
        room_list = db.execute(
            "SELECT * FROM rooms ORDER BY room_no"
        ).fetchall()

    content = """
    <div class="panel">
        <h2>Add New Room</h2>
        <form method="POST">
            <label>Room Number</label>
            <input name="room_no" placeholder="e.g. 105" required>

            <label>Room Type</label>
            <select name="room_type" required>
                <option value="Single">Single</option>
                <option value="Double">Double</option>
                <option value="Deluxe">Deluxe</option>
                <option value="VIP">VIP</option>
            </select>

            <label>Price Per Day (BDT)</label>
            <input type="number" name="price" min="1"
                   step="0.01" required>

            <button type="submit">Add Room</button>
        </form>
    </div>

    <div class="panel">
        <h2>Room List</h2>
        <div class="table-wrap">
        <table>
            <tr>
                <th>Room No.</th>
                <th>Type</th>
                <th>Price/Day</th>
                <th>Status</th>
            </tr>
            {% for room in room_list %}
            <tr>
                <td>{{ room.room_no }}</td>
                <td>{{ room.room_type }}</td>
                <td>{{ "%.2f"|format(room.price) }} BDT</td>
                <td>{{ room.status }}</td>
            </tr>
            {% endfor %}
        </table>
        </div>
    </div>
    """
    return page(content, room_list=room_list)


# ---------------- NEW BOOKING ----------------
@app.route("/book", methods=["GET", "POST"])
def new_booking():
    if request.method == "POST":
        customer = request.form.get("customer", "").strip()
        phone = request.form.get("phone", "").strip()

        try:
            room_id = int(request.form.get("room_id", ""))
            days = int(request.form.get("days", ""))

            if not customer or not phone:
                raise ValueError("Enter customer name and phone number.")

            if days < 1:
                raise ValueError("Days must be at least 1.")

            with get_db() as db:
                room = db.execute(
                    "SELECT * FROM rooms WHERE id=? AND status='Available'",
                    (room_id,)
                ).fetchone()

                if room is None:
                    raise ValueError("Selected room is not available.")

                total = room["price"] * days

                db.execute("""
                    INSERT INTO bookings
                    (customer, phone, room_id, days, total)
                    VALUES (?, ?, ?, ?, ?)
                """, (customer, phone, room_id, days, total))

                db.execute(
                    "UPDATE rooms SET status='Occupied' WHERE id=?",
                    (room_id,)
                )

            flash("Booking created successfully!")
            return redirect(url_for("bookings"))

        except ValueError as error:
            flash(str(error))
        except (TypeError, sqlite3.Error):
            flash("Could not create booking. Please check your information.")

    with get_db() as db:
        available_rooms = db.execute("""
            SELECT * FROM rooms WHERE status='Available'
            ORDER BY room_no
        """).fetchall()

    content = """
    <div class="panel">
        <h2>New Customer Booking</h2>
        {% if available_rooms %}
        <form method="POST">
            <label>Customer Name</label>
            <input name="customer" required>

            <label>Phone Number</label>
            <input name="phone" required>

            <label>Select Room</label>
            <select name="room_id" required>
                {% for room in available_rooms %}
                <option value="{{ room.id }}">
                    Room {{ room.room_no }} - {{ room.room_type }}
                    ({{ "%.2f"|format(room.price) }} BDT/day)
                </option>
                {% endfor %}
            </select>

            <label>Number of Days</label>
            <input type="number" name="days" min="1" value="1" required>

            <button type="submit">Confirm Booking</button>
        </form>
        {% else %}
        <p>No rooms are currently available. Add a room or check out a guest first.</p>
        {% endif %}
    </div>
    """
    return page(content, available_rooms=available_rooms)


# ---------------- BOOKINGS ----------------
@app.route("/bookings")
def bookings():
    with get_db() as db:
        booking_list = db.execute("""
            SELECT bookings.*, rooms.room_no, rooms.room_type
            FROM bookings
            JOIN rooms ON bookings.room_id = rooms.id
            ORDER BY bookings.id DESC
        """).fetchall()

    content = """
    <div class="panel">
        <h2>Booking Records</h2>
        <div class="table-wrap">
        <table>
            <tr>
                <th>ID</th>
                <th>Customer</th>
                <th>Phone</th>
                <th>Room</th>
                <th>Days</th>
                <th>Total (BDT)</th>
                <th>Status</th>
                <th>Action</th>
            </tr>
            {% for b in booking_list %}
            <tr>
                <td>{{ b.id }}</td>
                <td>{{ b.customer }}</td>
                <td>{{ b.phone }}</td>
                <td>{{ b.room_no }} ({{ b.room_type }})</td>
                <td>{{ b.days }}</td>
                <td>{{ "%.2f"|format(b.total) }}</td>
                <td>{{ b.status }}</td>
                <td>
                {% if b.status == 'Booked' %}
                    <form method="POST" action="/checkout/{{ b.id }}">
                        <button class="success" type="submit">
                            Check Out
                        </button>
                    </form>
                {% else %}
                    Completed
                {% endif %}
                </td>
            </tr>
            {% else %}
            <tr><td colspan="8">No bookings found.</td></tr>
            {% endfor %}
        </table>
        </div>
    </div>
    """
    return page(content, booking_list=booking_list)


# ---------------- CHECK OUT ----------------
@app.route("/checkout/<int:booking_id>", methods=["POST"])
def checkout(booking_id):
    with get_db() as db:
        booking = db.execute(
            "SELECT * FROM bookings WHERE id=? AND status='Booked'",
            (booking_id,)
        ).fetchone()

        if booking:
            db.execute(
                "UPDATE bookings SET status='Checked Out' WHERE id=?",
                (booking_id,)
            )
            db.execute(
                "UPDATE rooms SET status='Available' WHERE id=?",
                (booking["room_id"],)
            )
            flash("Customer checked out successfully!")
        else:
            flash("Booking not found or already completed.")

    return redirect(url_for("bookings"))


# ---------------- RUN APPLICATION ----------------
if __name__ == "__main__":
    init_db()
    print("Hotel Management System is running!")
    print("Open http://127.0.0.1:5000 in your browser.")
    app.run(debug=True)
