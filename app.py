from flask import Flask, render_template, request, redirect, session, flash
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret123"

# ---- MongoDB Connection ----
client = MongoClient("mongodb://localhost:27017/")
db = client["CollegeDB"]
users = db["users"]
students = db["students"]

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return redirect("/login")


# ---------- REGISTER ----------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        users.insert_one({
            "username": request.form["username"],
            "password": generate_password_hash(request.form["password"])
        })
        return redirect("/login")
    return render_template("register.html")


# ---------- LOGIN ----------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = users.find_one({"username": request.form["username"]})

        if user and check_password_hash(user["password"], request.form["password"]):
            session["user"] = user["username"]
            return redirect("/dashboard")
        else:
            return "Invalid Login"

    return render_template("login.html")


# ---------- DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    return render_template("dashboard.html", user=session["user"])


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------- ADD STUDENT ----------
@app.route("/add", methods=["GET","POST"])
def add_student():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        students.insert_one({
            "name": request.form["name"],
            "year": request.form["year"],
            "course": request.form["course"],
            "owner": session["user"]
        })

        flash("Student data added successfully!")
        return redirect("/view")

    return render_template("add_student.html")


# ---------- VIEW STUDENTS (User specific + pagination) ----------
@app.route("/view")
def view_students():
    if "user" not in session:
        return redirect("/login")

    page = int(request.args.get("page", 1))
    limit = 5
    skip = (page - 1) * limit

    total = students.count_documents({"owner": session["user"]})

    all_students = students.find(
        {"owner": session["user"]}
    ).skip(skip).limit(limit)

    total_pages = (total + limit - 1) // limit

    return render_template(
        "view_students.html",
        students=all_students,
        page=page,
        total_pages=total_pages
    )


# ---------- EDIT STUDENT ----------
@app.route("/edit/<id>", methods=["GET","POST"])
def edit_student(id):
    if "user" not in session:
        return redirect("/login")

    student = students.find_one({
        "_id": ObjectId(id),
        "owner": session["user"]
    })

    if not student:
        return "Unauthorized access"

    if request.method == "POST":
        students.update_one(
            {"_id": ObjectId(id), "owner": session["user"]},
            {"$set":{
                "name": request.form["name"],
                "year": request.form["year"],
                "course": request.form["course"]
            }}
        )
        flash("Student data updated successfully!")
        return redirect("/view")

    return render_template("edit_student.html", student=student)


# ---------- DELETE STUDENT ----------
@app.route("/delete/<id>")
def delete_student(id):
    if "user" not in session:
        return redirect("/login")

    students.delete_one({
        "_id": ObjectId(id),
        "owner": session["user"]
    })

    flash("Student data deleted successfully!")
    return redirect("/view")


# --------- RUN APP ----------
if __name__ == "__main__":
    app.run(debug=True)
