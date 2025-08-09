from flask import Blueprint, redirect, url_for, session, request, jsonify, render_template, flash
from authlib.integrations.flask_client import OAuth
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
import os
import secrets
import random
import string
from datetime import datetime, timedelta
from pymongo import MongoClient
from bson import ObjectId
import re

auth_bp = Blueprint("auth", __name__)
oauth = OAuth()
mail = Mail()


def init_oauth(app):
    oauth.init_app(app)
    oauth.register(
        name="google",
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        access_token_url="https://oauth2.googleapis.com/token",
        authorize_url="https://accounts.google.com/o/oauth2/auth",
        userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",
        client_kwargs={"scope": "openid email profile"},
        jwks_uri='https://www.googleapis.com/oauth2/v3/certs'
    )


def init_mail(app):
    """Initialize Flask-Mail"""
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
    app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER')
    mail.init_app(app)


def get_mongo_client():
    """Get MongoDB client"""
    return MongoClient("mongodb://localhost:27017/")


def is_valid_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def is_strong_password(password):
    """Check if password meets strength requirements"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    return True, "Password is strong"


def generate_2fa_code():
    """Generate a 6-digit 2FA code"""
    return ''.join(random.choices(string.digits, k=6))


def send_2fa_email(email, code, name="", purpose="registration"):
    """Send 2FA code via email with beautiful HTML template"""
    try:
        from email_templates import EmailTemplates

        html_content, subject = EmailTemplates.verification_email(name if name else "there", code, purpose)

        msg = Message(
            subject=subject,
            recipients=[email],
            html=html_content
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


def send_welcome_email(email, name):
    """Send welcome email after successful verification"""
    try:
        from email_templates import EmailTemplates

        html_content, subject = EmailTemplates.welcome_email(name)

        msg = Message(
            subject=subject,
            recipients=[email],
            html=html_content
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending welcome email: {e}")
        return False


# Google OAuth routes (unchanged)
@auth_bp.route("/login/google")
def login():
    nonce = secrets.token_urlsafe(16)
    session["nonce"] = nonce
    redirect_uri = url_for("auth.callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri, nonce=nonce)


@auth_bp.route("/callback")
def callback():
    token = oauth.google.authorize_access_token()
    user = oauth.google.parse_id_token(token, nonce=session.get("nonce"))
    session["user"] = user
    session.pop("nonce", None)
    return redirect("/home")


# Email/Password registration and login routes
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    try:
        data = request.get_json() if request.is_json else request.form
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        name = data.get("name", "").strip()

        # Validation
        if not email or not password or not name:
            return jsonify({"error": "All fields are required"}), 400

        if not is_valid_email(email):
            return jsonify({"error": "Invalid email format"}), 400

        is_strong, message = is_strong_password(password)
        if not is_strong:
            return jsonify({"error": message}), 400

        # Check if user already exists
        client = get_mongo_client()
        db = client.Interview_Assistant
        existing_user = db.users.find_one({"email": email})

        if existing_user:
            return jsonify({"error": "User already exists with this email"}), 400

        # Hash password
        password_hash = generate_password_hash(password)

        # Generate 2FA code
        code = generate_2fa_code()
        code_expires = datetime.now() + timedelta(minutes=10)

        # Store user temporarily (pending verification)
        temp_user = {
            "email": email,
            "name": name,
            "password_hash": password_hash,
            "verification_code": code,
            "code_expires": code_expires,
            "verified": False,
            "created_at": datetime.now()
        }

        db.temp_users.insert_one(temp_user)

        # Send 2FA code
        if send_2fa_email(email, code, name):
            session["pending_email"] = email
            return jsonify({"success": True, "message": "Verification code sent to your email"})
        else:
            return jsonify({"error": "Failed to send verification code"}), 500

    except Exception as e:
        print(f"Registration error: {e}")
        return jsonify({"error": "Registration failed"}), 500


@auth_bp.route("/verify", methods=["GET", "POST"])
def verify():
    if request.method == "GET":
        pending_email = session.get("pending_email")
        if not pending_email:
            return redirect("/register")
        return render_template("verify.html", email=pending_email)

    try:
        data = request.get_json() if request.is_json else request.form
        code = data.get("code", "").strip()
        email = session.get("pending_email")

        if not email or not code:
            return jsonify({"error": "Invalid request"}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Find temp user
        temp_user = db.temp_users.find_one({"email": email})
        if not temp_user:
            return jsonify({"error": "Verification session expired"}), 400

        # Check if code expired
        if datetime.now() > temp_user["code_expires"]:
            db.temp_users.delete_one({"email": email})
            session.pop("pending_email", None)
            return jsonify({"error": "Verification code expired"}), 400

        # Verify code
        if temp_user["verification_code"] != code:
            return jsonify({"error": "Invalid verification code"}), 400

        # Create verified user
        user = {
            "email": temp_user["email"],
            "name": temp_user["name"],
            "password_hash": temp_user["password_hash"],
            "verified": True,
            "created_at": temp_user["created_at"],
            "updated_at": datetime.now()
        }

        db.users.insert_one(user)
        db.temp_users.delete_one({"email": email})

        # Log in user
        session["user"] = {
            "email": user["email"],
            "name": user["name"],
            "verified_via": "email"
        }
        session.pop("pending_email", None)

        # Send welcome email
        send_welcome_email(user["email"], user["name"])

        return jsonify({"success": True, "message": "Account verified successfully"})

    except Exception as e:
        print(f"Verification error: {e}")
        return jsonify({"error": "Verification failed"}), 500


@auth_bp.route("/login/email", methods=["POST"])
def email_login():
    try:
        data = request.get_json() if request.is_json else request.form
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Find user
        user = db.users.find_one({"email": email, "verified": True})
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"error": "Invalid email or password"}), 401

        # Generate 2FA code
        code = generate_2fa_code()
        code_expires = datetime.now() + timedelta(minutes=10)

        # Store 2FA code
        db.login_codes.update_one(
            {"email": email},
            {
                "$set": {
                    "code": code,
                    "expires": code_expires,
                    "created_at": datetime.now()
                }
            },
            upsert=True
        )

        # Send 2FA code
        if send_2fa_email(email, code, user["name"], "login"):
            session["login_email"] = email
            return jsonify({"success": True, "message": "Verification code sent to your email"})
        else:
            return jsonify({"error": "Failed to send verification code"}), 500

    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({"error": "Login failed"}), 500


@auth_bp.route("/verify_login", methods=["GET", "POST"])
def verify_login():
    if request.method == "GET":
        login_email = session.get("login_email")
        if not login_email:
            return redirect("/")
        return render_template("verify_login.html", email=login_email)

    try:
        data = request.get_json() if request.is_json else request.form
        code = data.get("code", "").strip()
        email = session.get("login_email")

        if not email or not code:
            return jsonify({"error": "Invalid request"}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Find login code
        login_code = db.login_codes.find_one({"email": email})
        if not login_code:
            return jsonify({"error": "No verification code found"}), 400

        # Check if code expired
        if datetime.now() > login_code["expires"]:
            db.login_codes.delete_one({"email": email})
            session.pop("login_email", None)
            return jsonify({"error": "Verification code expired"}), 400

        # Verify code
        if login_code["code"] != code:
            return jsonify({"error": "Invalid verification code"}), 400

        # Get user details
        user = db.users.find_one({"email": email, "verified": True})
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Log in user
        session["user"] = {
            "email": user["email"],
            "name": user["name"],
            "verified_via": "email"
        }
        session.pop("login_email", None)
        db.login_codes.delete_one({"email": email})

        return jsonify({"success": True, "message": "Login successful"})

    except Exception as e:
        print(f"Login verification error: {e}")
        return jsonify({"error": "Login verification failed"}), 500


@auth_bp.route("/resend_code", methods=["POST"])
def resend_code():
    try:
        email = session.get("pending_email") or session.get("login_email")
        if not email:
            return jsonify({"error": "No active verification session"}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Generate new code
        code = generate_2fa_code()
        code_expires = datetime.now() + timedelta(minutes=10)

        # Determine if this is registration or login
        if session.get("pending_email"):
            # Registration verification
            result = db.temp_users.update_one(
                {"email": email},
                {"$set": {
                    "verification_code": code,
                    "code_expires": code_expires
                }}
            )
            user = db.temp_users.find_one({"email": email})
        else:
            # Login verification
            result = db.login_codes.update_one(
                {"email": email},
                {"$set": {
                    "code": code,
                    "expires": code_expires
                }},
                upsert=True
            )
            user = db.users.find_one({"email": email})

        if not user:
            return jsonify({"error": "User not found"}), 404

        # Send new code
        if send_2fa_email(email, code, user.get("name", "")):
            return jsonify({"success": True, "message": "New verification code sent"})
        else:
            return jsonify({"error": "Failed to send verification code"}), 500

    except Exception as e:
        print(f"Resend code error: {e}")
        return jsonify({"error": "Failed to resend code"}), 500


@auth_bp.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        return render_template("forgot_password.html")

    try:
        data = request.get_json() if request.is_json else request.form
        email = data.get("email", "").strip().lower()

        if not email or not is_valid_email(email):
            return jsonify({"error": "Valid email is required"}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Check if user exists
        user = db.users.find_one({"email": email, "verified": True})
        if not user:
            # Don't reveal if user exists or not
            return jsonify({"success": True, "message": "If the email exists, a reset code has been sent"})

        # Generate reset code
        code = generate_2fa_code()
        code_expires = datetime.now() + timedelta(minutes=15)  # 15 minutes for password reset

        # Store reset code
        db.password_resets.update_one(
            {"email": email},
            {
                "$set": {
                    "code": code,
                    "expires": code_expires,
                    "created_at": datetime.now()
                }
            },
            upsert=True
        )

        # Send reset code
        try:
            from email_templates import EmailTemplates
            html_content, subject = EmailTemplates.password_reset_email(user['name'], code)
            msg = Message(subject=subject, recipients=[email], html=html_content)
            mail.send(msg)
        except:
            pass  # Don't reveal email sending failures

        return jsonify({"success": True, "message": "If the email exists, a reset code has been sent"})

    except Exception as e:
        print(f"Forgot password error: {e}")
        return jsonify({"error": "Request failed"}), 500


@auth_bp.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    if request.method == "GET":
        return render_template("reset_password.html")

    try:
        data = request.get_json() if request.is_json else request.form
        email = data.get("email", "").strip().lower()
        code = data.get("code", "").strip()
        new_password = data.get("password", "")

        if not email or not code or not new_password:
            return jsonify({"error": "All fields are required"}), 400

        # Validate new password
        is_strong, message = is_strong_password(new_password)
        if not is_strong:
            return jsonify({"error": message}), 400

        client = get_mongo_client()
        db = client.Interview_Assistant

        # Find reset code
        reset_request = db.password_resets.find_one({"email": email})
        if not reset_request:
            return jsonify({"error": "Invalid reset request"}), 400

        # Check if code expired
        if datetime.now() > reset_request["expires"]:
            db.password_resets.delete_one({"email": email})
            return jsonify({"error": "Reset code expired"}), 400

        # Verify code
        if reset_request["code"] != code:
            return jsonify({"error": "Invalid reset code"}), 400

        # Update password
        new_password_hash = generate_password_hash(new_password)
        result = db.users.update_one(
            {"email": email, "verified": True},
            {"$set": {
                "password_hash": new_password_hash,
                "updated_at": datetime.now()
            }}
        )

        if result.matched_count == 0:
            return jsonify({"error": "User not found"}), 404

        # Clean up reset code
        db.password_resets.delete_one({"email": email})

        return jsonify({"success": True, "message": "Password reset successfully"})

    except Exception as e:
        print(f"Reset password error: {e}")
        return jsonify({"error": "Password reset failed"}), 500