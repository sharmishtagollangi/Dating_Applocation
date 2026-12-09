import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import UniqueConstraint, and_, or_

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///dating_app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    city = db.Column(db.String(100), nullable=False)
    bio = db.Column(db.String(500), default="")
    interests = db.Column(db.String(300), default="")
    photo_url = db.Column(db.String(500), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    to_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("from_user_id", "to_user_id"),)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    body = db.Column(db.String(2000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def is_match(user_a, user_b):
    return (Like.query.filter_by(from_user_id=user_a, to_user_id=user_b).first()
            and Like.query.filter_by(from_user_id=user_b, to_user_id=user_a).first())

def matched_user_ids(user_id):
    liked_by_me = {x.to_user_id for x in Like.query.filter_by(from_user_id=user_id).all()}
    liked_me = {x.from_user_id for x in Like.query.filter_by(to_user_id=user_id).all()}
    return liked_by_me & liked_me

@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("discover"))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("discover"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        age_raw = request.form.get("age", "")
        city = request.form.get("city", "").strip()
        try:
            age = int(age_raw)
        except ValueError:
            age = 0
        if not name or not email or not city or len(password) < 8 or age < 18 or age > 120:
            flash("Enter valid details. You must be 18+ and password must be at least 8 characters.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html")
        user = User(name=name, email=email, age=age, city=city,
                    bio=request.form.get("bio", "").strip()[:500],
                    interests=request.form.get("interests", "").strip()[:300],
                    photo_url=request.form.get("photo_url", "").strip()[:500])
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Welcome! Your profile is ready.", "success")
        return redirect(url_for("discover"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("discover"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

@app.route("/discover")
@login_required
def discover():
    liked_ids = {x.to_user_id for x in Like.query.filter_by(from_user_id=current_user.id).all()}
    people = User.query.filter(User.id != current_user.id).filter(~User.id.in_(liked_ids)).order_by(User.created_at.desc()).all()
    return render_template("discover.html", people=people)

@app.route("/like/<int:user_id>", methods=["POST"])
@login_required
def like(user_id):
    person = db.session.get(User, user_id)
    if not person or person.id == current_user.id:
        abort(404)
    if not Like.query.filter_by(from_user_id=current_user.id, to_user_id=person.id).first():
        db.session.add(Like(from_user_id=current_user.id, to_user_id=person.id))
        db.session.commit()
    if is_match(current_user.id, person.id):
        flash(f"It's a match with {person.name}! You can now message each other.", "success")
    else:
        flash("Like sent.", "info")
    return redirect(url_for("discover"))

@app.route("/matches")
@login_required
def matches():
    ids = matched_user_ids(current_user.id)
    people = User.query.filter(User.id.in_(ids)).all() if ids else []
    return render_template("matches.html", people=people)

@app.route("/chat/<int:user_id>", methods=["GET", "POST"])
@login_required
def chat(user_id):
    if user_id not in matched_user_ids(current_user.id):
        abort(403)
    person = db.session.get(User, user_id)
    if not person:
        abort(404)
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if body and len(body) <= 2000:
            db.session.add(Message(sender_id=current_user.id, receiver_id=person.id, body=body))
            db.session.commit()
        return redirect(url_for("chat", user_id=user_id))
    messages = Message.query.filter(
        or_(
            and_(Message.sender_id == current_user.id, Message.receiver_id == person.id),
            and_(Message.sender_id == person.id, Message.receiver_id == current_user.id)
        )
    ).order_by(Message.created_at.asc()).all()
    return render_template("chat.html", person=person, messages=messages)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", "").strip()[:80]
        current_user.city = request.form.get("city", "").strip()[:100]
        current_user.bio = request.form.get("bio", "").strip()[:500]
        current_user.interests = request.form.get("interests", "").strip()[:300]
        current_user.photo_url = request.form.get("photo_url", "").strip()[:500]
        try:
            age = int(request.form.get("age", current_user.age))
            if age >= 18 and age <= 120:
                current_user.age = age
        except ValueError:
            pass
        if not current_user.name or not current_user.city:
            flash("Name and city are required.", "danger")
        else:
            db.session.commit()
            flash("Profile updated.", "success")
            return redirect(url_for("profile"))
    return render_template("profile.html")

@app.route("/health")
def health():
    return {"status": "ok"}

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
