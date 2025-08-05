import os
from flask import Flask, render_template, request, redirect, session, url_for, jsonify
from flask_pymongo import PyMongo
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from auth import auth_bp, init_oauth
from gemini_utils import generate_next_question, analyze_response, generate_interview_summary
from cv_parser import parse_cv
import json
from datetime import datetime
from bson import ObjectId
import re

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB limit
app.config["MONGO_URI"] = "mongodb://localhost:27017/Interview_Assistant"


# Custom template filter for newlines to <br> tags
@app.template_filter('nl2br')
def nl2br_filter(text):
    """Convert newlines to <br> tags"""
    if not text:
        return text
    # Replace \n with <br> and also handle \r\n
    text = text.replace('\r\n', '<br>').replace('\n', '<br>').replace('\r', '<br>')
    return text


mongo = PyMongo(app)
init_oauth(app)
app.register_blueprint(auth_bp)


@app.route("/")
def index():
    return render_template("login.html")


@app.route("/home")
def home():
    if "user" not in session:
        return redirect("/")

    # Get recent chat sessions for display
    recent_sessions = list(mongo.db.ChatSessions.find(
        {"user_email": session["user"]["email"]},
        {"title": 1, "created_at": 1, "updated_at": 1, "chat_history": 1}
    ).sort("updated_at", -1).limit(5))

    # Convert ObjectId to string for template
    for sess in recent_sessions:
        sess["_id"] = str(sess["_id"])

    return render_template("home.html", user=session["user"], recent_sessions=recent_sessions)


@app.route("/upload_resume", methods=["POST"])
def upload_resume():
    if "user" not in session:
        return redirect("/")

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
        chat_session = {
            "user_email": session["user"]["email"],
            "title": f"Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "resume": parsed_text,
            "resume_filename": filename,
            "specialties": specialties,
            "questions": [first_question],
            "chat_history": [],
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }

        result = mongo.db.ChatSessions.insert_one(chat_session)
        session_id = str(result.inserted_id)

        # Store current session info
        session["current_session_id"] = session_id
        session["questions"] = [first_question]
        print(f"DEBUG: Created new session with ID: {session_id}")

        return redirect("/chat")

    except Exception as e:
        print(f"ERROR in upload_resume: {e}")
        return redirect("/home?error=upload_failed")


@app.route("/chat")
@app.route("/chat/<session_id>")
def chat(session_id=None):
    if "user" not in session:
        return redirect("/")

    if session_id:
        # Load specific chat session
        try:
            chat_session = mongo.db.ChatSessions.find_one({
                "_id": ObjectId(session_id),
                "user_email": session["user"]["email"]
            })

            if not chat_session:
                return redirect("/home?error=session_not_found")

            # Update session data
            session["current_session_id"] = session_id
            session["questions"] = chat_session.get("questions", [])

            print(f"DEBUG: Loaded session {session_id} with {len(chat_session.get('chat_history', []))} messages")

        except Exception as e:
            print(f"ERROR loading session: {e}")
            return redirect("/home?error=invalid_session")
    else:
        # Check if we have a current session
        session_id = session.get("current_session_id")
        if not session_id:
            return redirect("/home")

    # Get chat history for sidebar
    chat_sessions = list(mongo.db.ChatSessions.find(
        {"user_email": session["user"]["email"]},
        {"title": 1, "created_at": 1, "updated_at": 1}
    ).sort("updated_at", -1))

    return render_template("chat.html",
                           session_id=session_id,
                           chat_sessions=chat_sessions)


@app.route("/api/chat_history/<session_id>")
def get_chat_history(session_id):
    """API endpoint to get chat history for a specific session"""
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    try:
        chat_session = mongo.db.ChatSessions.find_one({
            "_id": ObjectId(session_id),
            "user_email": session["user"]["email"]
        })

        if not chat_session:
            return {"error": "Session not found"}, 404

        return {
            "chat_history": chat_session.get("chat_history", []),
            "questions": chat_session.get("questions", []),
            "title": chat_session.get("title", "Untitled Session")
        }

    except Exception as e:
        print(f"ERROR getting chat history: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/api/chat_sessions")
def get_chat_sessions():
    """API endpoint to get all chat sessions for the current user"""
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    try:
        sessions = list(mongo.db.ChatSessions.find(
            {"user_email": session["user"]["email"]},
            {"title": 1, "created_at": 1, "updated_at": 1}
        ).sort("updated_at", -1))

        # Convert ObjectId to string for JSON serialization
        for session_doc in sessions:
            session_doc["_id"] = str(session_doc["_id"])
            session_doc["created_at"] = session_doc["created_at"].isoformat()
            session_doc["updated_at"] = session_doc["updated_at"].isoformat()

        return {"sessions": sessions}

    except Exception as e:
        print(f"ERROR getting chat sessions: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/send_response", methods=["POST"])
def send_response():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    try:
        email = session["user"]["email"]
        answer = request.form.get("answer")
        session_id = session.get("current_session_id")

        if not session_id:
            return {"error": "No active session"}, 400

        # Get current session
        chat_session = mongo.db.ChatSessions.find_one({
            "_id": ObjectId(session_id),
            "user_email": email
        })

        if not chat_session:
            return {"error": "Session not found"}, 404

        cv_text = chat_session.get("resume", "")
        specialties = chat_session.get("specialties", "")
        full_cv_text = cv_text + "\n" + specialties
        chat_history = chat_session.get("chat_history", [])
        questions = chat_session.get("questions", [])
        current_question = questions[-1] if questions else "Describe your experience."

        print(f"DEBUG: Current question: {current_question}")
        print(f"DEBUG: User answer: {answer}")

        # Analyze response with full context
        feedback = analyze_response(current_question, answer, chat_history)

        # Add to chat history
        chat_history.append({
            "question": current_question,
            "answer": answer,
            "feedback": feedback,
            "timestamp": datetime.now()
        })

        # Generate next question with full context
        next_question = generate_next_question(full_cv_text, chat_history)
        questions.append(next_question)

        # Update database
        mongo.db.ChatSessions.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": {
                "chat_history": chat_history,
                "questions": questions,
                "updated_at": datetime.now(),
                "title": f"Interview - {datetime.now().strftime('%Y-%m-%d %H:%M')}"  # Update title with latest time
            }}
        )

        # Update session
        session["questions"] = questions

        print(f"DEBUG: Feedback: {feedback}")
        print(f"DEBUG: Next question: {next_question}")

        return {"feedback": feedback, "next_question": next_question}

    except Exception as e:
        print(f"ERROR in send_response: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/new_chat")
def new_chat():
    """Start a new chat session"""
    if "user" not in session:
        return redirect("/")

    # Clear current session data
    session.pop("current_session_id", None)
    session.pop("questions", None)

    return redirect("/home")


@app.route("/delete_session/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """Delete a chat session"""
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    try:
        result = mongo.db.ChatSessions.delete_one({
            "_id": ObjectId(session_id),
            "user_email": session["user"]["email"]
        })

        if result.deleted_count == 0:
            return {"error": "Session not found"}, 404

        # If this was the current session, clear it
        if session.get("current_session_id") == session_id:
            session.pop("current_session_id", None)
            session.pop("questions", None)

        return {"success": True}

    except Exception as e:
        print(f"ERROR deleting session: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/interview_summary/<session_id>")
def interview_summary(session_id):
    """Generate and display interview summary"""
    if "user" not in session:
        return redirect("/")

    try:
        chat_session = mongo.db.ChatSessions.find_one({
            "_id": ObjectId(session_id),
            "user_email": session["user"]["email"]
        })

        if not chat_session:
            return redirect("/home?error=session_not_found")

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


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True, port=5000)