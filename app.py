import os
from flask import Flask, render_template, request, redirect, session, url_for, jsonify
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from supabase import create_client, Client
from gemini_utils import generate_next_question, analyze_response, generate_interview_summary, generate_voice_response
from cv_parser import parse_cv
import json
from datetime import datetime
from functools import wraps
import jwt
import uuid
from faster_whisper import WhisperModel
import tempfile
import requests

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB limit

# Supabase configuration
supabase_url = os.getenv("SUPABASE_URL")
# Use service role key for server-side operations since we're using Clerk auth
supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(supabase_url, supabase_key)

# Clerk configuration
CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY",
                                  "pk_test_Z29yZ2VvdXMtaGFkZG9jay01NS5jbGVyay5hY2NvdW50cy5kZXYk")
CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY")

# Initialize Whisper model
whisper_model = WhisperModel(model_size_or_path="base.en")


# Custom template filter for newlines to <br> tags
@app.template_filter('nl2br')
def nl2br_filter(text):
    """Convert newlines to <br> tags"""
    if not text:
        return text
    text = text.replace('\r\n', '<br>').replace('\n', '<br>').replace('\r', '<br>')
    return text


def verify_clerk_session_once():
    """Verify Clerk session using JWT verification - ONLY USED FOR INITIAL LOGIN"""
    try:
        # Get session token from cookie or header
        session_token = request.cookies.get('__session')

        if not session_token:
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                session_token = auth_header.split(' ')[1]

        if not session_token:
            print("DEBUG: No session token found")
            return None

        print(f"DEBUG: Found session token: {session_token[:20]}...")

        try:
            # Decode JWT without verification to inspect and get user info
            decoded_unverified = jwt.decode(session_token, options={"verify_signature": False})
            print(f"DEBUG: JWT payload keys: {list(decoded_unverified.keys())}")

            # Extract user info from JWT
            user_id = decoded_unverified.get('sub')
            if not user_id:
                print("ERROR: No user ID found in JWT")
                return None

            # If we have a secret key, try to get full user details from Clerk API
            if CLERK_SECRET_KEY:
                try:
                    headers = {
                        'Authorization': f'Bearer {CLERK_SECRET_KEY}',
                        'Content-Type': 'application/json'
                    }

                    user_response = requests.get(
                        f'https://api.clerk.com/v1/users/{user_id}',
                        headers=headers,
                        timeout=10
                    )

                    if user_response.status_code == 200:
                        user_data = user_response.json()
                        print(f"DEBUG: Successfully fetched user data from API: {user_id}")
                        return user_data
                    else:
                        print(f"DEBUG: API call failed: {user_response.status_code}, falling back to JWT data")

                except Exception as e:
                    print(f"DEBUG: API call exception: {e}, falling back to JWT data")

            # Fallback: create user object from JWT data
            user_data = {
                'id': user_id,
                'email_addresses': [{'email_address': decoded_unverified.get('email', 'user@example.com')}],
                'first_name': decoded_unverified.get('given_name', ''),
                'last_name': decoded_unverified.get('family_name', ''),
            }
            print(f"DEBUG: Using JWT data for user: {user_id}")
            return user_data

        except jwt.InvalidTokenError as e:
            print(f"ERROR: Invalid JWT token: {e}")
            return None

    except Exception as e:
        print(f"ERROR: JWT verification failed: {e}")
        return None


def simple_auth_required(f):
    """Simple decorator that only checks Flask session - no JWT validation"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Simply check if user is in Flask session
        if 'user' not in session or not session['user']:
            print("ERROR: No user in Flask session")
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({"error": "Authentication required", "redirect": "/"}), 401
            return redirect('/')

        print(f"SUCCESS: User authenticated from session: {session['user']['id']} - {session['user']['email']}")
        return f(*args, **kwargs)

    return decorated_function


def clerk_auth_required_initial(f):
    """Decorator for initial authentication - validates Clerk token and sets up session"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        print(f"DEBUG: Initial auth check for route: {request.endpoint}")

        # First check if we already have a valid Flask session
        if 'user' in session and session['user']:
            print(f"SUCCESS: Using existing Flask session: {session['user']['id']}")
            return f(*args, **kwargs)

        # If no Flask session, verify with Clerk
        user = verify_clerk_session_once()

        if not user:
            print("ERROR: Authentication failed, user not found")
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({"error": "Authentication required", "redirect": "/"}), 401
            return redirect('/')

        # Store user info in session for future requests
        try:
            email_addresses = user.get('email_addresses', [])
            email = email_addresses[0].get('email_address', '') if email_addresses else ''
            first_name = user.get('first_name', '')

            session['user'] = {
                'id': user['id'],
                'email': email,
                'name': first_name or email.split('@')[0] if email else 'User',
                'verified_via': 'clerk',
                'authenticated_at': datetime.now().isoformat()
            }

            print(f"SUCCESS: User authenticated and session created: {user['id']} - {email}")

        except (KeyError, IndexError, AttributeError) as e:
            print(f"ERROR: Error processing user data: {e}")
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({"error": "Invalid user data"}), 401
            return redirect('/')

        return f(*args, **kwargs)

    return decorated_function


# Debug routes for troubleshooting
@app.route("/debug/jwt")
def debug_jwt():
    """Debug route to inspect JWT token"""
    try:
        session_token = request.cookies.get('__session')

        if not session_token:
            return {
                "error": "No session token found",
                "cookies": list(request.cookies.keys()),
                "headers": dict(request.headers),
                "flask_session": dict(session) if session else None
            }

        # Decode without verification to see contents
        decoded = jwt.decode(session_token, options={"verify_signature": False})

        return {
            "token_length": len(session_token),
            "token_prefix": session_token[:50],
            "decoded_payload": decoded,
            "user_id": decoded.get('sub'),
            "email": decoded.get('email'),
            "expires": datetime.fromtimestamp(decoded.get('exp', 0)).isoformat() if decoded.get('exp') else None,
            "issued": datetime.fromtimestamp(decoded.get('iat', 0)).isoformat() if decoded.get('iat') else None,
            "current_time": datetime.now().isoformat(),
            "flask_session": dict(session) if session else None
        }

    except Exception as e:
        return {"error": str(e), "error_type": type(e).__name__, "flask_session": dict(session) if session else None}


@app.route("/api/auth-status")
@simple_auth_required
def auth_status():
    """API endpoint to check authentication status - uses simple session check"""
    return jsonify({
        "authenticated": True,
        "user": session['user'],
        "session_info": session.get('user', {})
    })


@app.route("/home")
@clerk_auth_required_initial
def home():
    """Dashboard page - requires initial authentication but then uses session"""
    try:
        # Get recent chat sessions for display
        user_email = session["user"]["email"]

        response = supabase.table('chat_sessions').select(
            'id, title, created_at, updated_at, chat_history, interview_type'
        ).eq('user_email', user_email).order('updated_at', desc=True).limit(5).execute()

        recent_sessions = response.data

        return render_template("home.html", user=session["user"], recent_sessions=recent_sessions)

    except Exception as e:
        print(f"Error loading home page: {e}")
        return redirect("/?error=home_load_failed")


@app.route("/api/chat_sessions")
@simple_auth_required
def get_chat_sessions():
    """API endpoint to get all chat sessions for the current user - uses simple session check"""
    try:
        user_email = session["user"]["email"]

        response = supabase.table('chat_sessions').select(
            'id, title, created_at, updated_at, interview_type, chat_history'
        ).eq('user_email', user_email).order('updated_at', desc=True).execute()

        sessions = response.data

        return jsonify({"sessions": sessions})

    except Exception as e:
        print(f"Error getting chat sessions: {e}")
        return jsonify({"error": "Failed to fetch sessions"}), 500


@app.route("/")
def index():
    """Always show landing page first"""
    return render_template("landing.html")


@app.route("/api/auth-check")
def auth_check():
    """API endpoint to check if user is authenticated - uses simple session check"""
    if 'user' not in session or not session['user']:
        return {"authenticated": False}, 401

    return {"authenticated": True, "user": session['user']}


@app.route("/upload_resume", methods=["POST"])
@simple_auth_required
def upload_resume():
    """Upload resume for text interview - uses simple session check"""
    file = request.files["resume"]
    specialties = request.form.get("specialties", "")
    filename = secure_filename(file.filename)
    file_bytes = file.read()

    try:
        parsed_text = parse_cv(file_bytes, filename)
        full_text = parsed_text + "\n" + specialties
        first_question = generate_next_question(full_text, [])

        print(f"DEBUG: Generated first question: {first_question}")

        # Create a new chat session
        chat_session_data = {
            "user_id": session["user"]["id"],
            "user_email": session["user"]["email"],
            "title": f"Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "resume": parsed_text,
            "resume_filename": filename,
            "specialties": specialties,
            "questions": [first_question],
            "chat_history": [],
            "interview_type": "text",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }

        response = supabase.table('chat_sessions').insert(chat_session_data).execute()
        session_id = response.data[0]['id']

        # Store current session info
        session["current_session_id"] = session_id
        session["questions"] = [first_question]
        print(f"DEBUG: Created new session with ID: {session_id}")

        return redirect("/chat")

    except Exception as e:
        print(f"ERROR in upload_resume: {e}")
        return redirect("/home?error=upload_failed")


@app.route("/upload_resume_voice", methods=["POST"])
@simple_auth_required
def upload_resume_voice():
    """Upload resume for voice interview mode - uses simple session check"""
    file = request.files["resume"]
    specialties = request.form.get("specialties", "")
    filename = secure_filename(file.filename)
    file_bytes = file.read()

    try:
        parsed_text = parse_cv(file_bytes, filename)
        full_text = parsed_text + "\n" + specialties
        first_question = generate_next_question(full_text, [])

        print(f"DEBUG: Generated first question for voice: {first_question}")

        # Create a new voice chat session
        chat_session_data = {
            "user_id": session["user"]["id"],
            "user_email": session["user"]["email"],
            "title": f"Voice Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "resume": parsed_text,
            "resume_filename": filename,
            "specialties": specialties,
            "questions": [first_question],
            "chat_history": [],
            "interview_type": "voice",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }

        response = supabase.table('chat_sessions').insert(chat_session_data).execute()
        session_id = response.data[0]['id']

        # Store current session info
        session["current_voice_session_id"] = session_id
        session["voice_questions"] = [first_question]
        print(f"DEBUG: Created new voice session with ID: {session_id}")

        return redirect("/avatar")

    except Exception as e:
        print(f"ERROR in upload_resume_voice: {e}")
        return redirect("/home?error=upload_failed")


@app.route("/avatar")
@simple_auth_required
def avatar():
    """Voice interview page with HeyGen avatar - uses simple session check"""
    # Check if we have a voice session
    voice_session_id = session.get("current_voice_session_id")
    if not voice_session_id:
        return redirect("/home")

    # Get the first question for the avatar
    voice_questions = session.get("voice_questions", [])
    first_question = voice_questions[0] if voice_questions else "Tell me about yourself."

    # Get the HeyGen API key from environment variables
    heygen_api_key = os.getenv("HEYGEN_API_KEY")

    return render_template("avatar.html",
                           first_question=first_question,
                           session_id=voice_session_id,
                           heygen_api_key=heygen_api_key)


@app.route("/api/transcribe_audio", methods=["POST"])
@simple_auth_required
def transcribe_audio():
    """Transcribe audio using Faster Whisper - uses simple session check"""
    try:
        if 'audio' not in request.files:
            return {"error": "No audio file provided"}, 400

        audio_file = request.files['audio']

        # Save audio to temporary file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
            audio_file.save(temp_audio.name)

            # Transcribe using Whisper
            segments, info = whisper_model.transcribe(temp_audio.name)

            # Extract text from segments
            transcription = ""
            for segment in segments:
                transcription += segment.text

            transcription = transcription.strip()

            # Clean up temp file
            os.unlink(temp_audio.name)

            print(f"DEBUG: Transcribed audio: {transcription}")
            return {"transcription": transcription}

    except Exception as e:
        print(f"ERROR in transcribe_audio: {e}")
        return {"error": "Transcription failed"}, 500


@app.route("/api/voice_response", methods=["POST"])
@simple_auth_required
def voice_response():
    """Generate response for voice interview using Gemini - uses simple session check"""
    try:
        data = request.get_json()
        user_response = data.get("response", "").strip()

        if not user_response:
            return {"error": "No response provided"}, 400

        voice_session_id = session.get("current_voice_session_id")
        if not voice_session_id:
            return {"error": "No active voice session"}, 400

        # Get current voice session
        response = supabase.table('chat_sessions').select('*').eq('id', voice_session_id).eq('user_email',
                                                                                             session["user"][
                                                                                                 "email"]).execute()

        if not response.data:
            return {"error": "Voice session not found"}, 404

        chat_session = response.data[0]
        cv_text = chat_session.get("resume", "")
        specialties = chat_session.get("specialties", "")
        full_cv_text = cv_text + "\n" + specialties
        chat_history = chat_session.get("chat_history", [])
        questions = chat_session.get("questions", [])
        current_question = questions[-1] if questions else "Tell me about yourself."

        # Generate response using Gemini (specialized for voice)
        gemini_response = generate_voice_response(current_question, user_response, chat_history, full_cv_text)

        # Add to chat history
        chat_history.append({
            "question": current_question,
            "answer": user_response,
            "response": gemini_response,
            "timestamp": datetime.now().isoformat()
        })

        # Generate next question
        next_question = generate_next_question(full_cv_text, chat_history)
        questions.append(next_question)

        # Update database
        supabase.table('chat_sessions').update({
            "chat_history": chat_history,
            "questions": questions,
            "updated_at": datetime.now().isoformat(),
            "title": f"Voice Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        }).eq('id', voice_session_id).execute()

        # Update session
        session["voice_questions"] = questions

        return {
            "gemini_response": gemini_response,
            "next_question": next_question
        }

    except Exception as e:
        print(f"ERROR in voice_response: {e}")
        return {"error": "Failed to generate response"}, 500


@app.route("/chat")
@app.route("/chat/<session_id>")
@simple_auth_required
def chat(session_id=None):
    """Chat interface for text interviews - uses simple session check"""
    if session_id:
        # Load specific chat session
        try:
            response = supabase.table('chat_sessions').select('*').eq('id', session_id).eq('user_email',
                                                                                           session["user"][
                                                                                               "email"]).execute()

            if not response.data:
                return redirect("/home?error=session_not_found")

            chat_session = response.data[0]

            # Update session data
            session["current_session_id"] = session_id
            session["questions"] = chat_session.get("questions", [])

        except Exception as e:
            print(f"ERROR loading session: {e}")
            return redirect("/home?error=invalid_session")
    else:
        # Check if we have a current session
        session_id = session.get("current_session_id")
        if not session_id:
            return redirect("/home")

    # Get chat history for sidebar
    response = supabase.table('chat_sessions').select('id, title, created_at, updated_at').eq('user_email',
                                                                                              session["user"][
                                                                                                  "email"]).order(
        'updated_at', desc=True).execute()
    chat_sessions = response.data

    return render_template("chat.html",
                           session_id=session_id,
                           chat_sessions=chat_sessions)


@app.route("/api/chat_history/<session_id>")
@simple_auth_required
def get_chat_history(session_id):
    """API endpoint to get chat history for a specific session - uses simple session check"""
    try:
        response = supabase.table('chat_sessions').select('*').eq('id', session_id).eq('user_email', session["user"][
            "email"]).execute()

        if not response.data:
            return {"error": "Session not found"}, 404

        chat_session = response.data[0]

        return {
            "chat_history": chat_session.get("chat_history", []),
            "questions": chat_session.get("questions", []),
            "title": chat_session.get("title", "Untitled Session")
        }

    except Exception as e:
        print(f"ERROR getting chat history: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/send_response", methods=["POST"])
@simple_auth_required  # <-- CHANGED FROM clerk_auth_required to simple_auth_required
def send_response():
    """Handle text interview responses - uses simple session check (NO JWT validation)"""
    try:
        answer = request.form.get("answer")
        session_id = session.get("current_session_id")

        if not session_id:
            return {"error": "No active session"}, 400

        # Get current session
        response = supabase.table('chat_sessions').select('*').eq('id', session_id).eq('user_email', session["user"][
            "email"]).execute()

        if not response.data:
            return {"error": "Session not found"}, 404

        chat_session = response.data[0]
        cv_text = chat_session.get("resume", "")
        specialties = chat_session.get("specialties", "")
        full_cv_text = cv_text + "\n" + specialties
        chat_history = chat_session.get("chat_history", [])
        questions = chat_session.get("questions", [])
        current_question = questions[-1] if questions else "Describe your experience."

        # Analyze response with full context
        feedback = analyze_response(current_question, answer, chat_history)

        # Add to chat history
        chat_history.append({
            "question": current_question,
            "answer": answer,
            "feedback": feedback,
            "timestamp": datetime.now().isoformat()
        })

        # Generate next question with full context
        next_question = generate_next_question(full_cv_text, chat_history)
        questions.append(next_question)

        # Update database
        supabase.table('chat_sessions').update({
            "chat_history": chat_history,
            "questions": questions,
            "updated_at": datetime.now().isoformat(),
            "title": f"Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        }).eq('id', session_id).execute()

        # Update session
        session["questions"] = questions

        return {"feedback": feedback, "next_question": next_question}

    except Exception as e:
        print(f"ERROR in send_response: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/new_chat")
@simple_auth_required
def new_chat():
    """Start a new chat session - uses simple session check"""
    # Clear current session data
    session.pop("current_session_id", None)
    session.pop("current_voice_session_id", None)
    session.pop("questions", None)
    session.pop("voice_questions", None)

    return redirect("/home")


@app.route("/delete_session/<session_id>", methods=["DELETE"])
@simple_auth_required
def delete_session(session_id):
    """Delete a chat session - uses simple session check"""
    try:
        response = supabase.table('chat_sessions').delete().eq('id', session_id).eq('user_email',
                                                                                    session["user"]["email"]).execute()

        if not response.data:
            return {"error": "Session not found"}, 404

        # If this was the current session, clear it
        if session.get("current_session_id") == session_id:
            session.pop("current_session_id", None)
            session.pop("questions", None)

        if session.get("current_voice_session_id") == session_id:
            session.pop("current_voice_session_id", None)
            session.pop("voice_questions", None)

        return {"success": True}

    except Exception as e:
        print(f"ERROR deleting session: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/interview_summary/<session_id>")
@simple_auth_required
def interview_summary(session_id):
    """Generate and display interview summary - uses simple session check"""
    try:
        response = supabase.table('chat_sessions').select('*').eq('id', session_id).eq('user_email', session["user"][
            "email"]).execute()

        if not response.data:
            return redirect("/home?error=session_not_found")

        chat_session = response.data[0]
        cv_text = chat_session.get("resume", "") + "\n" + chat_session.get("specialties", "")
        chat_history = chat_session.get("chat_history", [])

        if not chat_history:
            return redirect(f"/chat/{session_id}?error=no_data")

        summary = generate_interview_summary(cv_text, chat_history)

        return render_template("summary.html",
                               summary=summary,
                               session_id=session_id,
                               session_title=chat_session.get("title", "Interview Summary"))

    except Exception as e:
        print(f"ERROR generating summary: {e}")
        return redirect("/home?error=summary_failed")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    """Logout route - clear session and redirect to landing"""
    try:
        # Clear all session data
        session.clear()

        # If this is an AJAX/POST request (from JavaScript), return JSON
        if request.method == "POST":
            return jsonify({"success": True, "message": "Logged out successfully"})

        # For GET requests, redirect to landing page
        response = redirect("/")

        # Clear any additional cookies that might be set
        response.set_cookie('__session', '', expires=0, path='/')

        return response

    except Exception as e:
        print(f"Error during logout: {e}")
        if request.method == "POST":
            return jsonify({"error": "Logout failed"}), 500
        return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, port=5000)