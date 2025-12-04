from flask import (
    Flask,
    render_template,
    jsonify,
    request,
    redirect,
    url_for,
    session,
    flash,
)

from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
import re
import json

app = Flask(__name__)

# TODO: change this in production
app.secret_key = "supersecret"

# MongoDB Configuration
# TODO: move this to environment variable in production
app.config["MONGO_URI"] = (
    "mongodb+srv://reddycherish76:Cherish1302@dataleak.zr189.mongodb.net/mvjcamusguide"
)

mongo = PyMongo(app)

# Collections
users_collection = mongo.db.users
places_collection = mongo.db.places
routes_collection = mongo.db.routes
class_allot_collection = mongo.db.class_allotments
college_info_collection = mongo.db.college_info  # New collection for general college info

# -------------------------
# Hardcoded Initial Data (used only for DB initialization; everything loaded from DB afterwards)
# -------------------------
# Principal
PRINCIPAL_NAME = "ajayan"

# Departments
DEPTS = ["CSE", "AIML", "DS", "CG", "ECE", "Others"]

# HODs by Department
HODS = {
    "CSE": "Prof. Alice Smith",
    "AIML": "Prof. Bob Johnson",
    "DS": "Prof. Carol Davis",
    "CG": "Prof. David Wilson",
    "ECE": "Prof. Eve Brown",
    "Others": "Prof. Frank Miller"
}

# Labs by Department
LABS = {
    "CSE": ["Computer Lab 1", "Computer Lab 2", "Networking Lab"],
    "AIML": ["AI/ML Lab", "Data Science Lab"],
    "DS": ["Data Analytics Lab", "Big Data Lab"],
    "CG": ["Graphics Lab", "Animation Lab"],
    "ECE": ["Electronics Lab", "Communication Lab"],
    "Others": ["General Science Lab", "Workshop Lab"]
}

# Workshops (general)
WORKSHOPS = [
    "Central Workshop",
    "Mechanical Workshop",
    "Electronics Workshop",
    "Carpentry Workshop"
]

# Teachers (sample; expand as needed)
TEACHERS = {
    "CSE": ["Dr. Alice Smith (HOD)", "Prof. Charlie Green", "Asst. Prof. Dana Lee"],
    "AIML": ["Prof. Bob Johnson (HOD)", "Dr. Eva White", "Asst. Prof. Frank Black"],
    "DS": ["Prof. Carol Davis (HOD)", "Dr. Grace Lee"],
    "CG": ["Prof. David Wilson (HOD)", "Asst. Prof. Henry Adams"],
    "ECE": ["Prof. Eve Brown (HOD)", "Dr. Iris Clark"],
    "Others": ["Prof. Frank Miller (HOD)", "Asst. Prof. Julia King"]
}

# -------------------------
# Initialize College Info in DB if not exists
# -------------------------
def init_college_info():
    # Principal
    if not college_info_collection.find_one({"key": "principal"}):
        college_info_collection.insert_one({"key": "principal", "value": PRINCIPAL_NAME})

    # HODs
    for dept, name in HODS.items():
        key = f"hod_{dept}"
        if not college_info_collection.find_one({"key": key}):
            college_info_collection.insert_one({"key": key, "value": name})

    # Labs
    for dept, lab_list in LABS.items():
        key = f"labs_{dept}"
        value = json.dumps(lab_list)
        if not college_info_collection.find_one({"key": key}):
            college_info_collection.insert_one({"key": key, "value": value})

    # Workshops
    key = "workshops"
    value = json.dumps(WORKSHOPS)
    if not college_info_collection.find_one({"key": key}):
        college_info_collection.insert_one({"key": key, "value": value})

    # Teachers
    for dept, teacher_list in TEACHERS.items():
        key = f"teachers_{dept}"
        value = json.dumps(teacher_list)
        if not college_info_collection.find_one({"key": key}):
            college_info_collection.insert_one({"key": key, "value": value})

init_college_info()  # Run on startup

# -------------------------
# Helper Functions (FIXED)
# -------------------------
def place_to_dict(place_doc):
    return {
        "_id": str(place_doc["_id"]),
        "name": place_doc["name"],
        "lat": place_doc["lat"],
        "lng": place_doc["lng"],
    }

def route_to_dict(route_doc):
    return {
        "_id": str(route_doc["_id"]),
        "start": str(route_doc["start"]),
        "end": str(route_doc["end"]),
        "path": route_doc["path"],
    }

def class_allot_to_dict(allot_doc):
    return {
        "_id": str(allot_doc["_id"]),  # FIXED: Added _id field
        "class_number": allot_doc["class_number"],
        "section": allot_doc["section"],
        "department": allot_doc.get("department", ""),
        "location": allot_doc.get("location", "Unknown"),
        "floor": allot_doc.get("floor", "Unknown"),
        "room": allot_doc.get("room", "Unknown"),
        "lat": allot_doc.get("lat"),
        "lng": allot_doc.get("lng"),
    }

def college_info_to_dict(info_doc):
    return {
        "_id": str(info_doc["_id"]),  # FIXED: Added _id field
        "key": info_doc["key"],
        "value": info_doc["value"],
    }

def get_college_info(key):
    """Helper to fetch from college_info_collection."""
    doc = college_info_collection.find_one({"key": key})
    if doc:
        return doc["value"]
    return None

# -------------------------
# Auth Routes
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # Find user in MongoDB
        user = users_collection.find_one({"username": username})
        if user:
            # Password assumed hashed in DB
            if check_password_hash(user["password"], password):
                session["username"] = username
                flash("Login successful!")
                return redirect(url_for("admin"))
            else:
                flash("Incorrect password")
        else:
            flash("User not found")

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required")
            return redirect(url_for("signup"))

        # Check if user already exists
        existing_user = users_collection.find_one({"username": username})
        if existing_user:
            flash("Username already taken")
            return redirect(url_for("signup"))

        # Hash password and store
        hashed_password = generate_password_hash(password)
        users_collection.insert_one(
            {
                "username": username,
                "password": hashed_password,
            }
        )

        flash("User created successfully! Please login.")
        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("Logged out successfully")
    return redirect(url_for("landing"))

# -------------------------
# Page Routes (FIXED ADMIN ROUTE)
# -------------------------
@app.route("/")
def landing():
    # Used by landing.html map (Leaflet)
    places = [place_to_dict(p) for p in places_collection.find()]
    return render_template("landing.html", places=places)

@app.route("/index")
def index():
    places = [place_to_dict(p) for p in places_collection.find()]
    return render_template("index.html", places=places)

@app.route("/admin")
def admin():
    if "username" not in session:
        flash("Please log in to access the admin panel.")
        return redirect(url_for("login"))

    places = [place_to_dict(p) for p in places_collection.find()]
    routes = [route_to_dict(r) for r in routes_collection.find()]
    class_allotments = [class_allot_to_dict(a) for a in class_allot_collection.find()]
    
    # FIXED: Transform college_info to include string _id
    college_infos = [college_info_to_dict(doc) for doc in college_info_collection.find()]

    return render_template(
        "admin.html",
        places=places,
        routes=routes,
        class_allotments=class_allotments,
        college_infos=college_infos,
    )

@app.route("/chatbot")
def chatbot():
    return render_template("chatbot.html")

# Route for Programs page
@app.route('/programs')
def programs():
    return render_template('Programs.html')

# Route for Campus Map page
@app.route('/campusmap')
def campusmap():
    return render_template('Campusmap.html')

# Route for Classrooms page
@app.route('/classrooms')
def classrooms():
    return render_template('Classrooms.html')

@app.route('/library')
def library():
    return render_template('library.html')

# Route for boys Hostel page
@app.route('/boys_hostel')
def boys_hostel():
    return render_template('Boys_hostel.html')

# Route for Admission page
@app.route('/admission')
def admission():
    return render_template('Admission.html')

# Route for Stationary page
@app.route('/stationary')
def stationary():
    return render_template('stationary.html')

@app.route('/bank')
def bank():
    return render_template('bank.html')

# Route for Parking page
@app.route('/parking')
def parking():
    return render_template('Parking.html')

# Route for Playground page
@app.route('/playground')
def playground():
    return render_template('Playground.html')

# Route for GYM page
@app.route('/gym')
def gym():
    return render_template('GYM.html')

# Route for Clubs page
@app.route('/clubs')
def clubs():
    return render_template('Clubs.html')

# Route for Auditorium page
@app.route('/auditorium')
def auditorium():
    return render_template('Auditorium.html')

# Route for Canteen page
@app.route('/canteen')
def canteen():
    return render_template('Canteen.html')

# -------------------------
# Places API
# -------------------------
@app.route("/api/places", methods=["GET"])
def api_get_places():
    places = [place_to_dict(p) for p in places_collection.find()]
    return jsonify(places)

@app.route("/api/places", methods=["POST"])
def api_add_place():
    data = request.get_json(silent=True) or {}

    name = data.get("name")
    lat = data.get("lat")
    lng = data.get("lng")

    if not (name and lat and lng):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        lat = float(lat)
        lng = float(lng)
    except (ValueError, TypeError):
        return jsonify({"error": "Latitude and longitude must be numeric"}), 400

    place_id = places_collection.insert_one(
        {"name": name.strip(), "lat": lat, "lng": lng}
    ).inserted_id

    return jsonify({"message": "Place added", "id": str(place_id)})

# -------------------------
# Routes API
# -------------------------
@app.route("/api/routes", methods=["GET"])
def api_get_routes():
    routes = [route_to_dict(r) for r in routes_collection.find()]
    return jsonify(routes)

@app.route("/api/routes", methods=["POST"])
def api_add_route():
    data = request.get_json(silent=True) or {}

    start = str(data.get("start", "")).strip()
    end = str(data.get("end", "")).strip()
    path = data.get("path")

    if not (start and end and path):
        return jsonify({"error": "Missing required fields"}), 400

    # Validate ObjectIds for start and end place references
    try:
        ObjectId(start)
        ObjectId(end)
    except Exception:
        return jsonify({"error": "Invalid start or end ID"}), 400

    route_id = routes_collection.insert_one(
        {"start": start, "end": end, "path": path}
    ).inserted_id

    return jsonify({"message": "Route added", "id": str(route_id)})

# -------------------------
# Class Allotments API (FULLY FIXED with DELETE)
# -------------------------
@app.route("/api/class_allotments", methods=["GET"])
def api_get_class_allotments():
    data = list(class_allot_collection.find())
    return jsonify([class_allot_to_dict(a) for a in data])

@app.route("/api/class_allotments", methods=["POST"])
def api_add_class_allotment():
    data = request.get_json(silent=True) or {}

    class_number = (data.get("class_number") or "").strip()
    section = (data.get("section") or "").strip().upper()
    department = (data.get("department") or "").strip()
    location = (data.get("location") or "Unknown").strip()
    floor = (data.get("floor") or "Unknown").strip()
    room = (data.get("room") or "Unknown").strip()
    lat = data.get("lat")
    lng = data.get("lng")

    if not (class_number and section):
        return jsonify({"error": "Missing data"}), 400

    # Upsert (update or insert) by class_number + section + department
    query = {"class_number": class_number, "section": section, "department": department}
    update_data = {
        "$set": {
            "class_number": class_number,
            "section": section,
            "department": department,
            "location": location,
            "floor": floor,
            "room": room,
        }
    }
    if lat is not None and lng is not None:
        try:
            update_data["$set"]["lat"] = float(lat)
            update_data["$set"]["lng"] = float(lng)
        except (ValueError, TypeError):
            return jsonify({"error": "Latitude and longitude must be numeric"}), 400

    class_allot_collection.update_one(query, update_data, upsert=True)
    return jsonify({"message": "Allotment saved"})

@app.route("/api/class_allotments/<id>", methods=["DELETE"])
def api_delete_class_allotment(id):
    try:
        result = class_allot_collection.delete_one({"_id": ObjectId(id)})
        if result.deleted_count > 0:
            return jsonify({"message": "Class allotment deleted successfully"}), 200
        else:
            return jsonify({"error": "Class allotment not found"}), 404
    except Exception:
        return jsonify({"error": "Invalid ID format"}), 400

# -------------------------
# College Info API (FULLY FIXED with DELETE)
# -------------------------
@app.route("/api/college_info", methods=["GET"])
def api_get_college_info():
    infos = [college_info_to_dict(doc) for doc in college_info_collection.find()]
    return jsonify(infos)

@app.route("/api/college_info", methods=["POST"])
def api_add_college_info():
    data = request.get_json(silent=True) or {}
    key = data.get("key")
    value = data.get("value")

    if not (key and value):
        return jsonify({"error": "Missing key or value"}), 400

    college_info_collection.update_one(
        {"key": key},
        {"$set": {"key": key, "value": value}},
        upsert=True
    )
    return jsonify({"message": "College info saved"})

@app.route("/api/college_info/<id>", methods=["DELETE"])
def api_delete_college_info(id):
    try:
        result = college_info_collection.delete_one({"_id": ObjectId(id)})
        if result.deleted_count > 0:
            return jsonify({"message": "College info deleted successfully"}), 200
        else:
            return jsonify({"error": "College info not found"}), 404
    except Exception:
        return jsonify({"error": "Invalid ID format"}), 400

# -------------------------
# Chatbot Logic API (Fully Enhanced for General College Info)
# -------------------------
@app.route("/api/chatbot", methods=["POST"])
def chatbot_response():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip().lower()
    department = (data.get("department") or "").strip()  # Added department filter

    if not question:
        return jsonify(
            {
                "answer": "Please ask a valid question about campus locations, routes, classrooms, Principal, HODs, labs, workshops, or other college info."
            }
        )

    # Fetch data used for matching
    places = [place_to_dict(p) for p in places_collection.find()]
    routes = [route_to_dict(r) for r in routes_collection.find()]
    class_allotments = [class_allot_to_dict(a) for a in class_allot_collection.find()]

    # Helper for name normalization
    def normalize_name(name: str) -> str:
        return name.strip().lower()

    name_to_place = {normalize_name(p["name"]): p for p in places}

    def find_place_by_name(name_part: str):
        name_part = normalize_name(name_part)
        if name_part in name_to_place:
            return name_to_place[name_part]
        # Partial match (fuzzy-like)
        for n, p in name_to_place.items():
            if name_part in n or any(word in n for word in name_part.split()):
                return p
        return None

    # -------------------------
    # General College Info Queries
    # -------------------------
    # Principal
    if "principal" in question:
        principal = get_college_info("principal")
        answer = f"The Principal of the college is {principal}. For more details, ask about HODs or departments!"
        return jsonify({"answer": answer})

    # HOD
    if "hod" in question:
        if department:
            hod_key = f"hod_{department}"
            hod = get_college_info(hod_key)
            if hod:
                answer = f"The HOD of {department} is {hod}. Need info on labs or teachers in {department}?"
            else:
                answer = f"No HOD info found for {department}. Please add via admin panel."
        else:
            dept_list = ", ".join(DEPTS)
            answer = f"Specify a department for HOD info (e.g., 'HOD of CSE'). Available: {dept_list}."
        return jsonify({"answer": answer})

    # Labs
    if any(word in question for word in ["lab", "labs"]):
        if department:
            labs_key = f"labs_{department}"
            labs_json = get_college_info(labs_key)
            if labs_json:
                lab_list = json.loads(labs_json)
                answer = f"Labs in {department}: {', '.join(lab_list)}. Locations available via 'route' mode."
            else:
                answer = f"No lab info found for {department}. Please add via admin panel."
        else:
            answer = f"Specify a department for lab details (e.g., 'Labs in CSE'). General workshops: {', '.join(json.loads(get_college_info('workshops') or '[]'))}."
        return jsonify({"answer": answer})

    # Workshops
    if "workshop" in question or "workshops" in question:
        workshops_json = get_college_info("workshops")
        workshop_list = json.loads(workshops_json) if workshops_json else []
        answer = f"Available workshops: {', '.join(workshop_list)}. For department-specific labs, select a department and ask!"
        return jsonify({"answer": answer})

    # Teachers/Faculty
    if any(word in question for word in ["teacher", "faculty", "professor"]):
        if department:
            teachers_key = f"teachers_{department}"
            teachers_json = get_college_info(teachers_key)
            if teachers_json:
                teacher_list = json.loads(teachers_json)
                answer = f"Key teachers in {department}: {', '.join(teacher_list)}. More details in admin panel."
            else:
                answer = f"No teacher info found for {department}. Please add via admin panel."
        else:
            answer = "Specify a department for faculty info (e.g., 'Teachers in AIML')."
        return jsonify({"answer": answer})

    # -------------------------
    # Enhanced Route matching:
    # "how to get from X to Y" or variations
    # -------------------------
    route_patterns = [
        r"how\s+to\s+(?:get|go|reach|navigate)\s+from\s+([\w\s]+)\s+to\s+([\w\s]+)\??",
        r"(?:directions|path)\s+(?:from\s+)?([\w\s]+)\s+(?:to\s+)?([\w\s]+)\??",
        r"route\s+([\w\s]+)\s+to\s+([\w\s]+)\??" 
    ]
    for pat in route_patterns:
        match_route = re.search(pat, question)
        if match_route:
            start_name = match_route.group(1).strip()
            end_name = match_route.group(2).strip()

            start_place = find_place_by_name(start_name)
            end_place = find_place_by_name(end_name)

            if not start_place or not end_place:
                answer = (
                    "Sorry, could not find one or both places. "
                    "Please check the names (e.g., 'Engineering Block') or try the interactive 'route' command in chat."
                )
                return jsonify({"answer": answer})

            direct_route = None
            for r in routes:
                if (
                    r["start"] == str(start_place["_id"])
                    and r["end"] == str(end_place["_id"])
                ) or (
                    r["start"] == str(end_place["_id"])
                    and r["end"] == str(start_place["_id"])
                ):
                    direct_route = r
                    break

            if direct_route:
                answer = (
                    f"Route available from {start_place['name']} to {end_place['name']}. "
                    "Use the 'route' command in chat for an interactive map, or check campus signboards."
                )
            else:
                answer = (
                    f"No direct mapped route from {start_place['name']} to {end_place['name']} yet. "
                    "Try the interactive 'route' mode or ask for help."
                )

            return jsonify({"answer": answer})

    # -------------------------
    # Enhanced Classroom matching (with department filter)
    # Flexible formats like "7C", "class 7 c", "room for 7C", etc.
    # -------------------------
    class_patterns = [
        r"where\s+(?:is\s+)?(\d+\s*[a-zA-Z]+)\s*(?:class|room|hall)\??",
        r"(?:location|info)\s+(?:of|for|on)\s+(\d+\s*[a-zA-Z]+)\s*(?:class|room)\??",
        r"(class|room)\s+(\d+\s*[a-zA-Z]+)\??",
        r"(\d+\s*[a-zA-Z]+)\s*(?:class|room|hall)\??"
    ]
    for pat in class_patterns:
        match_class = re.search(pat, question)
        if match_class:
            raw_id = match_class.group(1).replace(" ", "") if len(match_class.groups()) > 0 and match_class.group(1) else match_class.group(2).replace(" ", "")
            raw_id = raw_id.upper()  # e.g. "7C"

            class_number = "".join(filter(str.isdigit, raw_id))
            section = raw_id.replace(class_number, "").upper()

            if not class_number or not section:
                answer = "Sorry, could not understand the class ID. Try like: 'Where is 7C?' or 'Class 7A room?'."
                return jsonify({"answer": answer})

            # Filter by department if provided
            filtered_allotments = class_allotments
            if department:
                filtered_allotments = [a for a in class_allotments if a["department"] == department]

            allotment = next(
                (
                    a
                    for a in filtered_allotments
                    if a["class_number"] == class_number and a["section"] == section
                ),
                None,
            )

            if allotment:
                location = allotment["location"]
                floor = allotment["floor"]
                room = allotment["room"]
                dept_msg = f" in {department}" if department else ""
                answer = (
                    f"Class {class_number}{section}{dept_msg} is in {location}, {floor} Floor, Room {room}. "
                    "You can ask for a route to it using 'route' mode!"
                )
                if allotment.get("lat") and allotment.get("lng"):
                    answer += f" (Map coordinates: {allotment['lat']}, {allotment['lng']})"
            else:
                answer = f"No allotment found for Class {class_number}{section} {'in ' + department if department else ''}. Check available classes in admin or try another."

            return jsonify({"answer": answer})

    # -------------------------
    # Enhanced Location-only questions:
    # "where is engineering block?" or "engineering block location"
    # -------------------------
    place_patterns = [
        r"where\s+(?:is\s+)?([\w\s]+)\??",
        r"(?:location|info)\s+(?:of|on)\s+([\w\s]+)\??",
        r"([\w\s]+)\s+(?:location|where)\??"
    ]
    for pat in place_patterns:
        match_where_place = re.search(pat, question)
        if match_where_place:
            place_name = match_where_place.group(1).strip()
            place = find_place_by_name(place_name)
            if place:
                answer = (
                    f"{place['name']} is a key campus spot—check the interactive map in 'route' mode to navigate there!"
                )
            else:
                answer = (
                    "Could not find that place. Try names like 'Canteen', 'Library', or 'Engineering Block'. "
                    "Or use 'route' for selection."
                )
            return jsonify({"answer": answer})

    # -------------------------
    # Fallback with more guidance (Updated for general info)
    # -------------------------
    dept_msg = f" (filtered to {department})" if department else ""
    workshops_json = get_college_info("workshops")
    workshop_list = json.loads(workshops_json) if workshops_json else []
    answer = (
        f'I can help with flexible queries{dept_msg}! Examples: '
        '"Where is 7C?", "Location of class 8B room?", '
        '"How to get from Library to Canteen?", '
        '"Who is the Principal?", "HOD of CSE", "Labs in AIML", "Workshops available" ({", ".join(workshop_list) if workshop_list else "None added yet"}), '
        'or type "route" for interactive navigation, or a section letter (A/B/C) for class lists.'
    )
    return jsonify({"answer": answer})

# -------------------------
# Main entry
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
