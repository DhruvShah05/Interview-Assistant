import os
from flask import Flask, render_template, request, redirect, session, url_for
from flask_pymongo import PyMongo
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from auth import auth_bp, init_oauth
from gemini_utils import generate_next_question, analyze_response
from cv_parser import parse_cv
import json

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB limit
app.config["MONGO_URI"] = "mongodb://localhost:27017/Interview_Assistant"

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
    return render_template("home.html", user=session["user"])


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

        # Store in database
        mongo.db.Users.update_one(
            {"email": session["user"]["email"]},
            {"$set": {
                "resume": parsed_text,
                "resume_filename": filename,
                "resume_file": file_bytes,
                "specialties": specialties,
                "questions": [first_question],
                "chat_history": []
            }},
            upsert=True
        )

        # Store in session
        session["questions"] = [first_question]
        print(f"DEBUG: Questions stored in session: {session['questions']}")

        return redirect("/chat")

    except Exception as e:
        print(f"ERROR in upload_resume: {e}")
        return redirect("/home?error=upload_failed")


@app.route("/chat")
def chat():
    if "user" not in session:
        return redirect("/")

    # Debug: Check if questions exist in session
    questions = session.get("questions", [])
    print(f"DEBUG: Questions in session: {questions}")

    if not questions:
        # If no questions in session, try to get from database
        email = session["user"]["email"]
        user_doc = mongo.db.Users.find_one({"email": email})
        if user_doc and user_doc.get("questions"):
            questions = user_doc["questions"]
            session["questions"] = questions
            print(f"DEBUG: Retrieved questions from DB: {questions}")
        else:
            print("DEBUG: No questions found in session or database")

    return render_template("chat.html")


@app.route("/send_response", methods=["POST"])
def send_response():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    try:
        email = session["user"]["email"]
        answer = request.form.get("answer")

        user_doc = mongo.db.Users.find_one({"email": email})
        if not user_doc:
            return {"error": "User not found"}, 404

        cv_text = user_doc.get("resume", "")
        chat_history = user_doc.get("chat_history", [])
        questions = user_doc.get("questions", [])
        current_question = questions[-1] if questions else "Describe your experience."

        print(f"DEBUG: Current question: {current_question}")
        print(f"DEBUG: User answer: {answer}")

        feedback = analyze_response(current_question, answer, chat_history)
        chat_history.append({"question": current_question, "answer": answer, "feedback": feedback})

        next_question = generate_next_question(cv_text, chat_history)
        questions.append(next_question)

        # Update database
        mongo.db.Users.update_one(
            {"email": email},
            {"$set": {
                "chat_history": chat_history,
                "questions": questions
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

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True, port=5000)