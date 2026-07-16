from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime, date, timedelta
import sqlite3, hashlib, re

app = Flask(__name__)
app.secret_key = "hostel_mgmt_secret_2026"
DB = "hostel.db"

ROOM_TYPES = ["Single", "Double", "Triple", "Dormitory"]
ROOM_RATES = {"Single": 8000, "Double": 6000, "Triple": 5000, "Dormitory": 3500}
FLOORS = ["Ground Floor", "1st Floor", "2nd Floor", "3rd Floor"]
MEAL_TYPES = ["Breakfast", "Lunch", "Dinner"]

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def hp(p): return hashlib.md5(p.encode()).hexdigest()
def today(): return date.today().strftime("%d/%m/%Y")
def now(): return datetime.now().strftime("%d/%m/%Y %H:%M")

def valid_email(e):
    return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', e.strip()) is not None

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY, name TEXT, email TEXT UNIQUE,
        password TEXT, role TEXT DEFAULT 'student',
        phone TEXT, created_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS rooms (
        id TEXT PRIMARY KEY, room_number TEXT UNIQUE,
        floor TEXT, room_type TEXT, capacity INTEGER,
        occupied INTEGER DEFAULT 0, rent REAL,
        amenities TEXT, status TEXT DEFAULT 'Available')''')

    c.execute('''CREATE TABLE IF NOT EXISTS students (
        id TEXT PRIMARY KEY, user_id TEXT, name TEXT,
        email TEXT, phone TEXT, parent_name TEXT,
        parent_phone TEXT, address TEXT, course TEXT,
        college TEXT, room_id TEXT, room_number TEXT,
        joining_date TEXT, checkout_date TEXT,
        status TEXT DEFAULT 'Active', photo_url TEXT,
        emergency_contact TEXT, blood_group TEXT,
        id_proof TEXT, created_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS fees (
        id TEXT PRIMARY KEY, student_id TEXT,
        student_name TEXT, room_number TEXT,
        fee_type TEXT, amount REAL,
        due_date TEXT, paid_date TEXT,
        payment_method TEXT DEFAULT 'Cash',
        status TEXT DEFAULT 'Pending',
        month_year TEXT, notes TEXT,
        created_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS meals (
        id TEXT PRIMARY KEY, meal_type TEXT,
        meal_date TEXT, menu TEXT,
        mess_charge REAL DEFAULT 0,
        created_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS meal_attendance (
        id TEXT PRIMARY KEY, student_id TEXT,
        student_name TEXT, meal_id TEXT,
        meal_type TEXT, meal_date TEXT,
        status TEXT DEFAULT 'Present',
        marked_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS complaints (
        id TEXT PRIMARY KEY, student_id TEXT,
        student_name TEXT, room_number TEXT,
        category TEXT, subject TEXT,
        description TEXT, priority TEXT DEFAULT 'Normal',
        status TEXT DEFAULT 'Open',
        assigned_to TEXT, resolution TEXT,
        raised_on TEXT, resolved_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS notices (
        id TEXT PRIMARY KEY, title TEXT,
        content TEXT, category TEXT,
        priority TEXT DEFAULT 'Normal',
        posted_by TEXT, target TEXT DEFAULT 'All',
        created_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS visitors (
        id TEXT PRIMARY KEY, student_id TEXT,
        student_name TEXT, room_number TEXT,
        visitor_name TEXT, visitor_relation TEXT,
        visitor_phone TEXT, purpose TEXT,
        check_in TEXT, check_out TEXT,
        id_proof TEXT, status TEXT DEFAULT 'Checked In')''')

    c.execute('''CREATE TABLE IF NOT EXISTS leaves (
        id TEXT PRIMARY KEY, student_id TEXT,
        student_name TEXT, room_number TEXT,
        leave_from TEXT, leave_to TEXT,
        reason TEXT, destination TEXT,
        contact_during_leave TEXT,
        status TEXT DEFAULT 'Pending',
        approved_by TEXT, remarks TEXT,
        applied_on TEXT, updated_on TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS inventory (
        id TEXT PRIMARY KEY, item_name TEXT,
        category TEXT, quantity INTEGER,
        unit TEXT, min_quantity INTEGER DEFAULT 5,
        last_updated TEXT, notes TEXT)''')

    # ── SEED DATA ──
    if not c.execute("SELECT 1 FROM users WHERE email='admin@hostel.com'").fetchone():
        users = [
            ("ADM001","Warden Singh","admin@hostel.com",hp("admin123"),"admin","9900001111",today()),
            ("STU001","Arjun Sharma","arjun@email.com",hp("stu123"),"student","9876500001",today()),
            ("STU002","Priya Nair","priya@email.com",hp("stu123"),"student","9876500002",today()),
            ("STU003","Fayaz Khan","fayaz@email.com",hp("stu123"),"student","9876500003",today()),
            ("STU004","Meera Reddy","meera@email.com",hp("stu123"),"student","9876500004",today()),
            ("STU005","Sameer Patil","sameer@email.com",hp("stu123"),"student","9876500005",today()),
        ]
        for u in users:
            c.execute("INSERT INTO users VALUES(?,?,?,?,?,?,?)", u)

    if not c.execute("SELECT 1 FROM rooms").fetchone():
        rooms = [
            ("R001","101","Ground Floor","Single",1,1,8000,"AC, Attached Bath, WiFi","Occupied"),
            ("R002","102","Ground Floor","Single",1,0,8000,"AC, Attached Bath, WiFi","Available"),
            ("R003","103","Ground Floor","Double",2,2,6000,"Fan, Attached Bath, WiFi","Occupied"),
            ("R004","104","Ground Floor","Double",2,1,6000,"Fan, Attached Bath, WiFi","Partial"),
            ("R005","201","1st Floor","Triple",3,3,5000,"AC, Common Bath, WiFi","Occupied"),
            ("R006","202","1st Floor","Triple",3,0,5000,"AC, Common Bath, WiFi","Available"),
            ("R007","203","1st Floor","Double",2,2,6000,"AC, Attached Bath, WiFi","Occupied"),
            ("R008","204","1st Floor","Dormitory",6,3,3500,"Fan, Common Bath","Partial"),
            ("R009","301","2nd Floor","Single",1,0,8000,"AC, Attached Bath, WiFi","Available"),
            ("R010","302","2nd Floor","Double",2,0,6000,"AC, Attached Bath, WiFi","Available"),
            ("R011","303","2nd Floor","Triple",3,2,5000,"Fan, Common Bath, WiFi","Partial"),
            ("R012","304","2nd Floor","Single",1,1,8000,"AC, Attached Bath, WiFi","Occupied"),
        ]
        c.executemany("INSERT INTO rooms VALUES(?,?,?,?,?,?,?,?,?)", rooms)

    if not c.execute("SELECT 1 FROM students").fetchone():
        students = [
            ("S001","STU001","Arjun Sharma","arjun@email.com","9876500001","Ramesh Sharma","9876100001","12 MG Road, Bangalore","B.Tech CSE","REVA University","R001","101","01/06/2025","","Active","","9876100001","O+","Aadhaar","01/06/2025"),
            ("S002","STU002","Priya Nair","priya@email.com","9876500002","Suresh Nair","9876100002","45 Park Street, Mysore","MBA","Christ University","R003","103","15/06/2025","","Active","","9876100002","A+","Aadhaar","15/06/2025"),
            ("S003","STU003","Fayaz Khan","fayaz@email.com","9876500003","Irfan Khan","9876100003","78 Gandhi Nagar, Hubli","BCA","SMD College","R003","103","01/07/2025","","Active","","9876100003","B+","Voter ID","01/07/2025"),
            ("S004","STU004","Meera Reddy","meera@email.com","9876500004","Ravi Reddy","9876100004","23 Lake View, Tumkur","B.Sc IT","Bangalore University","R005","201","10/07/2025","","Active","","9876100004","AB+","Aadhaar","10/07/2025"),
            ("S005","STU005","Sameer Patil","sameer@email.com","9876500005","Vijay Patil","9876100005","56 Civil Lines, Dharwad","B.Com","Karnatak University","R007","203","20/07/2025","","Active","","9876100005","O-","Aadhaar","20/07/2025"),
        ]
        c.executemany("INSERT INTO students VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", students)

    if not c.execute("SELECT 1 FROM fees").fetchone():
        fees = [
            ("F001","S001","Arjun Sharma","101","Monthly Rent",8000,"05/06/2025","03/06/2025","UPI","Paid","June 2025","",today()),
            ("F002","S001","Arjun Sharma","101","Mess Charges",2500,"05/06/2025","04/06/2025","Cash","Paid","June 2025","",today()),
            ("F003","S001","Arjun Sharma","101","Monthly Rent",8000,"05/07/2025","","","Pending","July 2025","",today()),
            ("F004","S002","Priya Nair","103","Monthly Rent",6000,"05/07/2025","02/07/2025","Card","Paid","July 2025","",today()),
            ("F005","S003","Fayaz Khan","103","Monthly Rent",6000,"05/07/2025","","","Pending","July 2025","",today()),
            ("F006","S004","Meera Reddy","201","Monthly Rent",5000,"05/07/2025","","","Overdue","July 2025","",today()),
            ("F007","S005","Sameer Patil","203","Monthly Rent",6000,"05/07/2025","05/07/2025","UPI","Paid","July 2025","",today()),
        ]
        c.executemany("INSERT INTO fees VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", fees)

    if not c.execute("SELECT 1 FROM meals").fetchone():
        meals = [
            ("M001","Breakfast",today(),"Idli Sambar, Tea, Banana",0,now()),
            ("M002","Lunch",today(),"Rice, Dal, Sabzi, Roti, Salad",0,now()),
            ("M003","Dinner",today(),"Chapati, Paneer Masala, Rice, Dal",0,now()),
        ]
        c.executemany("INSERT INTO meals VALUES(?,?,?,?,?,?)", meals)

    if not c.execute("SELECT 1 FROM complaints").fetchone():
        complaints = [
            ("C001","S001","Arjun Sharma","101","Plumbing","Water leakage in bathroom","Tap is leaking continuously since 2 days","High","Open","","",now(),""),
            ("C002","S002","Priya Nair","103","Electrical","Fan not working","Ceiling fan stopped working","Normal","In Progress","Electrician",""  ,now(),""),
            ("C003","S004","Meera Reddy","201","Housekeeping","Room cleaning pending","Room not cleaned for 3 days","Normal","Resolved","Staff","Cleaned and sanitized",now(),today()),
        ]
        c.executemany("INSERT INTO complaints VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", complaints)

    if not c.execute("SELECT 1 FROM notices").fetchone():
        notices = [
            ("N001","Hostel Fees Due","Monthly hostel fees for July 2025 are due by 5th July. Please pay on time to avoid late charges.","Fee","High","Warden Singh","All",now()),
            ("N002","Mess Menu Updated","New nutritious mess menu has been updated for the month. Special Sunday meals included.","General","Normal","Warden Singh","All",now()),
            ("N003","Water Supply Disruption","Water supply will be disrupted on 15th July from 10 AM to 2 PM for maintenance.","Maintenance","High","Warden Singh","All",now()),
            ("N004","Guest Policy Reminder","Reminder: Guests are allowed only between 9 AM to 8 PM. All visitors must register at reception.","Rules","Normal","Warden Singh","All",now()),
        ]
        c.executemany("INSERT INTO notices VALUES(?,?,?,?,?,?,?,?)", notices)

    if not c.execute("SELECT 1 FROM visitors").fetchone():
        visitors = [
            ("V001","S001","Arjun Sharma","101","Ramesh Sharma","Father","9876100001","Personal Visit","10:00 AM 01/07/2025","12:30 PM 01/07/2025","Aadhaar","Checked Out"),
            ("V002","S003","Fayaz Khan","103","Irfan Khan","Brother","9876100003","Document Delivery","02:00 PM 05/07/2025","","Voter ID","Checked In"),
        ]
        c.executemany("INSERT INTO visitors VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", visitors)

    if not c.execute("SELECT 1 FROM leaves").fetchone():
        leaves = [
            ("L001","S001","Arjun Sharma","101","10/07/2025","12/07/2025","Festival at home","Bangalore","9876500001","Approved","Warden Singh","Approved for festival","01/07/2025",today()),
            ("L002","S002","Priya Nair","103","15/07/2025","16/07/2025","Medical appointment","Mysore","9876500002","Pending","","",today(),today()),
        ]
        c.executemany("INSERT INTO leaves VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", leaves)

    if not c.execute("SELECT 1 FROM inventory").fetchone():
        inventory = [
            ("I001","Rice (kg)","Kitchen",50,"kg",10,today(),""),
            ("I002","Dal (kg)","Kitchen",20,"kg",5,today(),""),
            ("I003","Cooking Oil (L)","Kitchen",15,"L",3,today(),""),
            ("I004","Bedsheet Set","Linen",25,"pcs",10,today(),""),
            ("I005","Pillow","Linen",30,"pcs",10,today(),""),
            ("I006","Cleaning Liquid","Housekeeping",10,"bottles",3,today(),""),
            ("I007","Broom","Housekeeping",8,"pcs",3,today(),""),
            ("I008","Toilet Paper","Housekeeping",50,"rolls",15,today(),""),
        ]
        c.executemany("INSERT INTO inventory VALUES(?,?,?,?,?,?,?,?)", inventory)

    conn.commit()
    conn.close()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def d(*a, **kw):
        if "user_id" not in session: return jsonify({"error":"Unauthorized"}),401
        return f(*a, **kw)
    return d

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def d(*a, **kw):
        if session.get("role") != "admin": return jsonify({"error":"Forbidden"}),403
        return f(*a, **kw)
    return d

# ── AUTH ──────────────────────────────────────────────────────
@app.route("/")
def index(): return redirect(url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        d = request.get_json()
        email = d.get("email","").strip()
        if not valid_email(email):
            return jsonify({"ok":False,"msg":"Please enter a valid email!"})
        conn = get_db()
        u = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
            (email, hp(d.get("password","")))).fetchone()
        conn.close()
        if u:
            session.update({"user_id":u["id"],"user_name":u["name"],
                            "role":u["role"],"user_email":u["email"]})
            return jsonify({"ok":True,"role":u["role"]})
        return jsonify({"ok":False,"msg":"Invalid email or password!"})
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/session")
def get_session():
    if "user_id" not in session: return jsonify({"logged_in":False})
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    conn.close()
    extra = dict(stu) if stu else {}
    return jsonify({"logged_in":True,"id":session["user_id"],"name":session["user_name"],
                    "role":session["role"],"email":session["user_email"],**extra})

# ── MODULE 1: DASHBOARD ───────────────────────────────────────
@app.route("/api/dashboard")
@login_required
def dashboard():
    conn = get_db()
    total_rooms    = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
    occupied_rooms = conn.execute("SELECT COUNT(*) FROM rooms WHERE status='Occupied'").fetchone()[0]
    available_rooms= conn.execute("SELECT COUNT(*) FROM rooms WHERE status='Available'").fetchone()[0]
    total_students = conn.execute("SELECT COUNT(*) FROM students WHERE status='Active'").fetchone()[0]
    pending_fees   = conn.execute("SELECT COALESCE(SUM(amount),0) FROM fees WHERE status IN ('Pending','Overdue')").fetchone()[0]
    open_complaints= conn.execute("SELECT COUNT(*) FROM complaints WHERE status='Open'").fetchone()[0]
    pending_leaves = conn.execute("SELECT COUNT(*) FROM leaves WHERE status='Pending'").fetchone()[0]
    visitors_in    = conn.execute("SELECT COUNT(*) FROM visitors WHERE status='Checked In'").fetchone()[0]
    monthly_revenue= conn.execute("SELECT COALESCE(SUM(amount),0) FROM fees WHERE status='Paid' AND created_on LIKE ?", (today()[:7]+"%",)).fetchone()[0]
    recent_complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY rowid DESC LIMIT 5").fetchall()]
    recent_fees    = [dict(r) for r in conn.execute("SELECT * FROM fees ORDER BY rowid DESC LIMIT 5").fetchall()]
    notices        = [dict(r) for r in conn.execute("SELECT * FROM notices ORDER BY rowid DESC LIMIT 4").fetchall()]
    today_meals    = [dict(r) for r in conn.execute("SELECT * FROM meals WHERE meal_date=?", (today(),)).fetchall()]
    # Student specific
    my_fees = my_complaints = my_leaves = []
    if session["role"] == "student":
        stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        if stu:
            my_fees       = [dict(r) for r in conn.execute("SELECT * FROM fees WHERE student_id=? ORDER BY rowid DESC LIMIT 3", (stu["id"],)).fetchall()]
            my_complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints WHERE student_id=? ORDER BY rowid DESC LIMIT 3", (stu["id"],)).fetchall()]
            my_leaves     = [dict(r) for r in conn.execute("SELECT * FROM leaves WHERE student_id=? ORDER BY rowid DESC LIMIT 3", (stu["id"],)).fetchall()]
    conn.close()
    return jsonify({
        "total_rooms":total_rooms,"occupied_rooms":occupied_rooms,
        "available_rooms":available_rooms,"total_students":total_students,
        "pending_fees":pending_fees,"open_complaints":open_complaints,
        "pending_leaves":pending_leaves,"visitors_in":visitors_in,
        "monthly_revenue":monthly_revenue,"recent_complaints":recent_complaints,
        "recent_fees":recent_fees,"notices":notices,"today_meals":today_meals,
        "my_fees":my_fees,"my_complaints":my_complaints,"my_leaves":my_leaves
    })

# ── MODULE 2: ROOM MANAGEMENT ─────────────────────────────────
@app.route("/api/rooms")
@login_required
def get_rooms():
    conn = get_db()
    rooms = [dict(r) for r in conn.execute("SELECT * FROM rooms ORDER BY room_number").fetchall()]
    conn.close()
    return jsonify(rooms)

@app.route("/api/rooms", methods=["POST"])
@admin_required
def add_room():
    d = request.get_json()
    rid = "R"+str(int(datetime.now().timestamp()))
    conn = get_db()
    conn.execute("INSERT INTO rooms VALUES(?,?,?,?,?,?,?,?,?)",
        (rid,d["room_number"],d["floor"],d["room_type"],int(d["capacity"]),
         0,float(d.get("rent",ROOM_RATES.get(d["room_type"],5000))),
         d.get("amenities",""),d.get("status","Available")))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/rooms/<rid>", methods=["PUT"])
@admin_required
def update_room(rid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE rooms SET room_number=?,floor=?,room_type=?,capacity=?,rent=?,amenities=?,status=? WHERE id=?",
        (d["room_number"],d["floor"],d["room_type"],int(d["capacity"]),
         float(d["rent"]),d.get("amenities",""),d.get("status","Available"),rid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/rooms/<rid>", methods=["DELETE"])
@admin_required
def delete_room(rid):
    conn = get_db()
    conn.execute("DELETE FROM rooms WHERE id=?", (rid,))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 3: STUDENT MANAGEMENT ─────────────────────────────
@app.route("/api/students")
@login_required
def get_students():
    conn = get_db()
    students = [dict(r) for r in conn.execute("SELECT * FROM students WHERE status='Active' ORDER BY name").fetchall()]
    conn.close()
    return jsonify(students)

@app.route("/api/students", methods=["POST"])
@admin_required
def add_student():
    d = request.get_json()
    sid = "S"+str(int(datetime.now().timestamp()))
    # Create user account
    uid = "STU"+str(int(datetime.now().timestamp()))
    conn = get_db()
    if not conn.execute("SELECT 1 FROM users WHERE email=?", (d["email"],)).fetchone():
        conn.execute("INSERT INTO users VALUES(?,?,?,?,?,?,?)",
            (uid,d["name"],d["email"],hp("hostel123"),"student",d.get("phone",""),today()))
    conn.execute("INSERT INTO students VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sid,uid,d["name"],d["email"],d.get("phone",""),d.get("parent_name",""),
         d.get("parent_phone",""),d.get("address",""),d.get("course",""),
         d.get("college",""),d.get("room_id",""),d.get("room_number",""),
         d.get("joining_date",today()),"","Active","",
         d.get("emergency_contact",""),d.get("blood_group",""),d.get("id_proof",""),today()))
    # Update room occupancy
    if d.get("room_id"):
        room = conn.execute("SELECT * FROM rooms WHERE id=?", (d["room_id"],)).fetchone()
        if room:
            new_occ = room["occupied"] + 1
            status = "Occupied" if new_occ >= room["capacity"] else "Partial"
            conn.execute("UPDATE rooms SET occupied=?, status=? WHERE id=?", (new_occ, status, d["room_id"]))
    conn.commit(); conn.close()
    return jsonify({"ok":True,"student_id":sid,"default_password":"hostel123"})

@app.route("/api/students/<sid>", methods=["PUT"])
@admin_required
def update_student(sid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE students SET name=?,phone=?,parent_name=?,parent_phone=?,address=?,course=?,college=?,blood_group=?,emergency_contact=? WHERE id=?",
        (d["name"],d.get("phone",""),d.get("parent_name",""),d.get("parent_phone",""),
         d.get("address",""),d.get("course",""),d.get("college",""),
         d.get("blood_group",""),d.get("emergency_contact",""),sid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/students/<sid>/checkout", methods=["PUT"])
@admin_required
def checkout_student(sid):
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if stu:
        conn.execute("UPDATE students SET status='Checked Out', checkout_date=? WHERE id=?", (today(), sid))
        if stu["room_id"]:
            room = conn.execute("SELECT * FROM rooms WHERE id=?", (stu["room_id"],)).fetchone()
            if room:
                new_occ = max(0, room["occupied"] - 1)
                status = "Available" if new_occ == 0 else "Partial"
                conn.execute("UPDATE rooms SET occupied=?, status=? WHERE id=?", (new_occ, status, stu["room_id"]))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 4: FEE MANAGEMENT ──────────────────────────────────
@app.route("/api/fees")
@login_required
def get_fees():
    conn = get_db()
    if session["role"] == "admin":
        fees = [dict(r) for r in conn.execute("SELECT * FROM fees ORDER BY rowid DESC").fetchall()]
    else:
        stu = conn.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        fees = [dict(r) for r in conn.execute("SELECT * FROM fees WHERE student_id=? ORDER BY rowid DESC", (stu["id"],)).fetchall()] if stu else []
    conn.close()
    return jsonify(fees)

@app.route("/api/fees", methods=["POST"])
@admin_required
def add_fee():
    d = request.get_json()
    fid = "F"+str(int(datetime.now().timestamp()))
    conn = get_db()
    conn.execute("INSERT INTO fees VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (fid,d["student_id"],d["student_name"],d.get("room_number",""),
         d["fee_type"],float(d["amount"]),d.get("due_date",""),
         "","","Pending",d.get("month_year",""),d.get("notes",""),today()))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/fees/<fid>/pay", methods=["PUT"])
@login_required
def pay_fee(fid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE fees SET status='Paid', paid_date=?, payment_method=? WHERE id=?",
        (today(), d.get("payment_method","Cash"), fid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/fees/<fid>", methods=["DELETE"])
@admin_required
def delete_fee(fid):
    conn = get_db()
    conn.execute("DELETE FROM fees WHERE id=?", (fid,))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 5: MEAL MANAGEMENT ─────────────────────────────────
@app.route("/api/meals")
@login_required
def get_meals():
    conn = get_db()
    meals = [dict(r) for r in conn.execute("SELECT * FROM meals ORDER BY rowid DESC LIMIT 21").fetchall()]
    conn.close()
    return jsonify(meals)

@app.route("/api/meals", methods=["POST"])
@admin_required
def add_meal():
    d = request.get_json()
    mid = "M"+str(int(datetime.now().timestamp()))
    conn = get_db()
    conn.execute("INSERT INTO meals VALUES(?,?,?,?,?,?)",
        (mid,d["meal_type"],d.get("meal_date",today()),d["menu"],float(d.get("mess_charge",0)),now()))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/meals/<mid>", methods=["PUT"])
@admin_required
def update_meal(mid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE meals SET meal_type=?,meal_date=?,menu=?,mess_charge=? WHERE id=?",
        (d["meal_type"],d["meal_date"],d["menu"],float(d.get("mess_charge",0)),mid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/meals/attendance", methods=["POST"])
@login_required
def mark_attendance():
    d = request.get_json()
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    if not stu:
        conn.close()
        return jsonify({"ok":False,"msg":"Student not found!"})
    existing = conn.execute("SELECT 1 FROM meal_attendance WHERE student_id=? AND meal_id=?",
        (stu["id"], d["meal_id"])).fetchone()
    if existing:
        conn.close()
        return jsonify({"ok":False,"msg":"Attendance already marked!"})
    aid = "A"+str(int(datetime.now().timestamp()))
    conn.execute("INSERT INTO meal_attendance VALUES(?,?,?,?,?,?,?,?)",
        (aid,stu["id"],stu["name"],d["meal_id"],d.get("meal_type",""),d.get("meal_date",today()),"Present",now()))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 6: COMPLAINTS ──────────────────────────────────────
@app.route("/api/complaints")
@login_required
def get_complaints():
    conn = get_db()
    if session["role"] == "admin":
        complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints ORDER BY rowid DESC").fetchall()]
    else:
        stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        complaints = [dict(r) for r in conn.execute("SELECT * FROM complaints WHERE student_id=? ORDER BY rowid DESC", (stu["id"],)).fetchall()] if stu else []
    conn.close()
    return jsonify(complaints)

@app.route("/api/complaints", methods=["POST"])
@login_required
def add_complaint():
    d = request.get_json()
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    if not stu and session["role"] != "admin":
        conn.close()
        return jsonify({"ok":False,"msg":"Student profile not found!"})
    cid = "C"+str(int(datetime.now().timestamp()))
    student_id = d.get("student_id", stu["id"] if stu else "")
    student_name = d.get("student_name", stu["name"] if stu else session["user_name"])
    room_number = d.get("room_number", stu["room_number"] if stu else "")
    conn.execute("INSERT INTO complaints VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (cid,student_id,student_name,room_number,
         d.get("category","General"),d["subject"],d["description"],
         d.get("priority","Normal"),"Open","","",now(),""))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/complaints/<cid>", methods=["PUT"])
@admin_required
def update_complaint(cid):
    d = request.get_json()
    conn = get_db()
    resolved_on = today() if d.get("status") == "Resolved" else ""
    conn.execute("UPDATE complaints SET status=?,assigned_to=?,resolution=?,resolved_on=? WHERE id=?",
        (d.get("status","Open"),d.get("assigned_to",""),d.get("resolution",""),resolved_on,cid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 7: NOTICE BOARD ────────────────────────────────────
@app.route("/api/notices")
@login_required
def get_notices():
    conn = get_db()
    notices = [dict(r) for r in conn.execute("SELECT * FROM notices ORDER BY rowid DESC").fetchall()]
    conn.close()
    return jsonify(notices)

@app.route("/api/notices", methods=["POST"])
@admin_required
def add_notice():
    d = request.get_json()
    nid = "N"+str(int(datetime.now().timestamp()))
    conn = get_db()
    conn.execute("INSERT INTO notices VALUES(?,?,?,?,?,?,?,?)",
        (nid,d["title"],d["content"],d.get("category","General"),
         d.get("priority","Normal"),session["user_name"],d.get("target","All"),now()))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/notices/<nid>", methods=["DELETE"])
@admin_required
def delete_notice(nid):
    conn = get_db()
    conn.execute("DELETE FROM notices WHERE id=?", (nid,))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 8: VISITOR MANAGEMENT ─────────────────────────────
@app.route("/api/visitors")
@login_required
def get_visitors():
    conn = get_db()
    if session["role"] == "admin":
        visitors = [dict(r) for r in conn.execute("SELECT * FROM visitors ORDER BY rowid DESC").fetchall()]
    else:
        stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        visitors = [dict(r) for r in conn.execute("SELECT * FROM visitors WHERE student_id=? ORDER BY rowid DESC", (stu["id"],)).fetchall()] if stu else []
    conn.close()
    return jsonify(visitors)

@app.route("/api/visitors", methods=["POST"])
@login_required
def add_visitor():
    d = request.get_json()
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    vid = "V"+str(int(datetime.now().timestamp()))
    student_id = d.get("student_id", stu["id"] if stu else "")
    student_name = d.get("student_name", stu["name"] if stu else session["user_name"])
    room_number = d.get("room_number", stu["room_number"] if stu else "")
    conn.execute("INSERT INTO visitors VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (vid,student_id,student_name,room_number,
         d["visitor_name"],d.get("visitor_relation",""),d.get("visitor_phone",""),
         d.get("purpose",""),now(),"",d.get("id_proof",""),"Checked In"))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/visitors/<vid>/checkout", methods=["PUT"])
@admin_required
def visitor_checkout(vid):
    conn = get_db()
    conn.execute("UPDATE visitors SET check_out=?, status='Checked Out' WHERE id=?", (now(), vid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 9: LEAVE MANAGEMENT ────────────────────────────────
@app.route("/api/leaves")
@login_required
def get_leaves():
    conn = get_db()
    if session["role"] == "admin":
        leaves = [dict(r) for r in conn.execute("SELECT * FROM leaves ORDER BY rowid DESC").fetchall()]
    else:
        stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        leaves = [dict(r) for r in conn.execute("SELECT * FROM leaves WHERE student_id=? ORDER BY rowid DESC", (stu["id"],)).fetchall()] if stu else []
    conn.close()
    return jsonify(leaves)

@app.route("/api/leaves", methods=["POST"])
@login_required
def apply_leave():
    d = request.get_json()
    conn = get_db()
    stu = conn.execute("SELECT * FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    if not stu:
        conn.close()
        return jsonify({"ok":False,"msg":"Student profile not found!"})
    lid = "L"+str(int(datetime.now().timestamp()))
    conn.execute("INSERT INTO leaves VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (lid,stu["id"],stu["name"],stu["room_number"],
         d["leave_from"],d["leave_to"],d["reason"],
         d.get("destination",""),d.get("contact_during_leave",stu["phone"]),
         "Pending","","",today(),today()))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/leaves/<lid>", methods=["PUT"])
@admin_required
def update_leave(lid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE leaves SET status=?,approved_by=?,remarks=?,updated_on=? WHERE id=?",
        (d.get("status","Pending"),session["user_name"],d.get("remarks",""),today(),lid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── MODULE 10: INVENTORY ──────────────────────────────────────
@app.route("/api/inventory")
@admin_required
def get_inventory():
    conn = get_db()
    items = [dict(r) for r in conn.execute("SELECT * FROM inventory ORDER BY category, item_name").fetchall()]
    conn.close()
    return jsonify(items)

@app.route("/api/inventory", methods=["POST"])
@admin_required
def add_inventory():
    d = request.get_json()
    iid = "I"+str(int(datetime.now().timestamp()))
    conn = get_db()
    conn.execute("INSERT INTO inventory VALUES(?,?,?,?,?,?,?,?)",
        (iid,d["item_name"],d.get("category","General"),int(d.get("quantity",0)),
         d.get("unit","pcs"),int(d.get("min_quantity",5)),today(),d.get("notes","")))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

@app.route("/api/inventory/<iid>", methods=["PUT"])
@admin_required
def update_inventory(iid):
    d = request.get_json()
    conn = get_db()
    conn.execute("UPDATE inventory SET item_name=?,category=?,quantity=?,unit=?,min_quantity=?,last_updated=?,notes=? WHERE id=?",
        (d["item_name"],d.get("category","General"),int(d["quantity"]),
         d.get("unit","pcs"),int(d.get("min_quantity",5)),today(),d.get("notes",""),iid))
    conn.commit(); conn.close()
    return jsonify({"ok":True})

# ── REPORTS ───────────────────────────────────────────────────
@app.route("/api/reports")
@admin_required
def get_reports():
    conn = get_db()
    total_collected = conn.execute("SELECT COALESCE(SUM(amount),0) FROM fees WHERE status='Paid'").fetchone()[0]
    total_pending   = conn.execute("SELECT COALESCE(SUM(amount),0) FROM fees WHERE status IN ('Pending','Overdue')").fetchone()[0]
    total_students  = conn.execute("SELECT COUNT(*) FROM students WHERE status='Active'").fetchone()[0]
    room_stats      = [dict(r) for r in conn.execute("SELECT room_type, COUNT(*) as count, SUM(occupied) as occupied_count FROM rooms GROUP BY room_type").fetchall()]
    complaint_stats = [dict(r) for r in conn.execute("SELECT status, COUNT(*) as count FROM complaints GROUP BY status").fetchall()]
    fee_stats       = [dict(r) for r in conn.execute("SELECT status, COUNT(*) as count, COALESCE(SUM(amount),0) as total FROM fees GROUP BY status").fetchall()]
    occupancy_rate  = conn.execute("SELECT ROUND(AVG(CAST(occupied AS FLOAT)/capacity*100),1) FROM rooms").fetchone()[0]
    conn.close()
    return jsonify({
        "total_collected":total_collected,"total_pending":total_pending,
        "total_students":total_students,"room_stats":room_stats,
        "complaint_stats":complaint_stats,"fee_stats":fee_stats,
        "occupancy_rate":occupancy_rate or 0
    })

if __name__ == "__main__":
    init_db()
    print("="*52)
    print("  🏠 HostelEase — Hostel Management System")
    print("="*52)
    print("  Open   : http://localhost:5000")
    print("  Admin  : admin@hostel.com / admin123")
    print("  Student: arjun@email.com / stu123")
    print("="*52)
    app.run(debug=True)
