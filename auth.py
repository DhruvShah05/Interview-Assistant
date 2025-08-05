from flask import Blueprint, redirect, url_for, session, request
from authlib.integrations.flask_client import OAuth
import os
import secrets

auth_bp = Blueprint("auth", __name__)
oauth = OAuth()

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

@auth_bp.route("/login/google")
def login():
    nonce = secrets.token_urlsafe(16)
    session["nonce"] = nonce  # Store in session for later
    redirect_uri = url_for("auth.callback", _external=True)
    return oauth.google.authorize_redirect(redirect_uri, nonce=nonce)

@auth_bp.route("/callback")
def callback():
    token = oauth.google.authorize_access_token()
    user = oauth.google.parse_id_token(token, nonce=session.get("nonce"))
    session["user"] = user
    session.pop("nonce", None)  # Clean up
    return redirect("/home")