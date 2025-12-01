# 🎤 AI Interview Assistant

An intelligent AI-powered interview preparation platform that conducts realistic mock technical interviews using voice interaction with an animated avatar. Built with Flask, Google Gemini AI, HeyGen avatar technology, and Deepgram speech recognition.

## 📋 Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Environment Variables](#environment-variables)
- [Usage Guide](#usage-guide)
- [Project Structure](#project-structure)
- [API Endpoints](#api-endpoints)
- [How It Works](#how-it-works)
- [Contributing](#contributing)

## 🎯 Overview

The AI Interview Assistant is a full-stack web application designed to help job seekers practice technical interviews in a realistic environment. The system analyzes uploaded resumes, conducts personalized voice-based interviews with an AI avatar, and provides comprehensive performance feedback.

## ✨ Key Features

### 🤖 **Intelligent Interview Conductor**
- **Resume Analysis**: Uploads and parses PDF resumes to tailor interview questions
- **Contextual Questioning**: Uses Google Gemini 2.5 Flash to generate relevant, progressive questions based on candidate's background
- **Session Memory**: Maintains conversation context throughout the interview for natural flow

### 🎭 **Immersive Avatar Experience**
- **HeyGen Integration**: Life-like AI avatar conducts the interview with realistic facial expressions and lip-sync
- **Real-time Voice Interaction**: Uses Deepgram for accurate speech-to-text conversion
- **Natural Conversation**: Avatar speaks questions aloud, creating an authentic interview atmosphere

### 👤 **User Management**
- **Clerk Authentication**: Secure user authentication and session management
- **Persistent Sessions**: Saves interview history and allows users to resume or review past interviews
- **Multi-session Support**: Users can conduct multiple interview sessions over time

### 📊 **Comprehensive Feedback**
- **AI-Powered Analysis**: Generates detailed performance summaries after each interview
- **Structured Feedback**: Covers strengths, areas for improvement, technical competencies, and communication skills
- **Actionable Insights**: Provides specific recommendations for future interview preparation

### 💾 **Data Persistence**
- **Supabase Integration**: Cloud-based PostgreSQL database for storing user data, chat sessions, and interview history
- **Resume Storage**: Securely stores resume PDFs in base64 format
- **Session Recovery**: Retrieve and review past interview sessions anytime

## 🏗️ System Architecture

<img width="841" alt="System Architecture Diagram" src="./diagram-export-11-18-2025-2_21_55-PM.png" />

### Architecture Overview

The system follows a client-server architecture with the following components:

1. **Frontend Layer**
   - HTML/CSS/JavaScript templates served by Flask
   - Real-time audio/video streaming for avatar interaction
   - Responsive UI with Tailwind CSS styling

2. **Backend Layer (Flask)**
   - RESTful API endpoints for all operations
   - Session management and authentication middleware
   - Business logic for interview flow orchestration

3. **AI/ML Services**
   - **Google Gemini API**: Question generation, conversation management, and summary creation
   - **HeyGen API**: Avatar animation and text-to-speech
   - **Deepgram API**: Speech-to-text transcription

4. **Data Layer**
   - **Supabase (PostgreSQL)**: User accounts, chat sessions, interview history
   - **In-Memory Storage**: Active session context and conversation state

5. **Authentication**
   - **Clerk**: User authentication, JWT token management, and session verification

## 🛠️ Technology Stack

### Backend
- **Flask** - Python web framework
- **Python 3.x** - Core programming language
- **google-genai** - Google Gemini AI integration
- **PyJWT** - JWT token handling
- **Supabase Python Client** - Database operations

### Frontend
- **HTML5/CSS3/JavaScript** - Core web technologies
- **Jinja2** - Template engine
- **Tailwind CSS** - Utility-first CSS framework (via CDN)

### Third-Party APIs
- **Google Gemini 2.5 Flash** - AI question generation and analysis
- **HeyGen** - Avatar animation and speech synthesis
- **Deepgram** - Speech-to-text transcription
- **Clerk** - Authentication and user management
- **Supabase** - Backend-as-a-Service (PostgreSQL database)

### Development Tools
- **python-dotenv** - Environment variable management
- **Werkzeug** - WSGI utility library
- **Requests** - HTTP library for API calls

## 📋 Prerequisites

Before setting up the project, ensure you have:

- **Python 3.8+** installed
- **pip** package manager
- Active accounts and API keys for:
  - [Google AI Studio](https://aistudio.google.com/) (Gemini API)
  - [HeyGen](https://www.heygen.com/) (Avatar API)
  - [Deepgram](https://deepgram.com/) (Speech-to-Text)
  - [Clerk](https://clerk.com/) (Authentication)
  - [Supabase](https://supabase.com/) (Database)

## 🚀 Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Interview-Assistant
```

### 2. Create Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the project root:

```bash
touch .env
```

Add the following configuration (see [Environment Variables](#environment-variables) section):

```env
FLASK_SECRET_KEY=your_random_secret_key
GEMINI_API_KEY=your_gemini_api_key
HEYGEN_API_KEY=your_heygen_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
CLERK_PUBLISHABLE_KEY=your_clerk_publishable_key
CLERK_SECRET_KEY=your_clerk_secret_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_KEY=your_supabase_service_key
```

### 5. Set Up Supabase Database

Create a `chat_sessions` table in your Supabase project:

```sql
CREATE TABLE chat_sessions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id TEXT NOT NULL,
  user_email TEXT NOT NULL,
  title TEXT,
  resume_pdf TEXT,
  resume_filename TEXT,
  specialties TEXT,
  questions JSONB DEFAULT '[]'::jsonb,
  chat_history JSONB DEFAULT '[]'::jsonb,
  interview_type TEXT DEFAULT 'voice',
  interview_summary TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create index for faster queries
CREATE INDEX idx_chat_sessions_user_email ON chat_sessions(user_email);
CREATE INDEX idx_chat_sessions_updated_at ON chat_sessions(updated_at DESC);
```

### 6. Run the Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `FLASK_SECRET_KEY` | Secret key for Flask session encryption | ✅ |
| `GEMINI_API_KEY` | Google Gemini API key for AI generation | ✅ |
| `HEYGEN_API_KEY` | HeyGen API key for avatar functionality | ✅ |
| `DEEPGRAM_API_KEY` | Deepgram API key for speech-to-text | ✅ |
| `CLERK_PUBLISHABLE_KEY` | Clerk publishable key for frontend auth | ✅ |
| `CLERK_SECRET_KEY` | Clerk secret key for backend verification | ✅ |
| `SUPABASE_URL` | Supabase project URL | ✅ |
| `SUPABASE_SERVICE_KEY` | Supabase service role key | ✅ |

## 📖 Usage Guide

### Starting an Interview

1. **Sign Up/Login**
   - Visit the landing page at `http://localhost:5000`
   - Click "Get Started" and authenticate via Clerk

2. **Upload Resume**
   - On the dashboard, click "Start New Interview"
   - Upload your resume in PDF format
   - Optionally specify technical specialties (e.g., "Python, Machine Learning")

3. **Begin Voice Interview**
   - You'll be directed to the avatar interview page
   - Grant microphone permissions when prompted
   - Wait for the avatar to initialize and ask the first question

4. **Respond to Questions**
   - Listen to each question from the AI avatar
   - Click the microphone button to record your answer
   - The system transcribes your speech and generates the next contextual question

5. **Complete Interview**
   - After 5-10 questions, you can end the interview
   - Navigate to the summary page to view detailed feedback

### Reviewing Past Interviews

- Access your dashboard to see all previous interview sessions
- Click on any session to view the full conversation
- Review AI-generated summaries and feedback

## 📁 Project Structure

```
Interview-Assistant/
│
├── app.py                          # Main Flask application
├── gemini_utils.py                 # Gemini AI integration utilities
├── cv_parser.py                    # Resume parsing (deprecated)
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables (gitignored)
├── README.md                       # Project documentation
│
├── templates/                      # HTML templates
│   ├── landing.html               # Landing/login page
│   ├── home.html                  # User dashboard
│   ├── avatar.html                # Voice interview with avatar
│   └── summary.html               # Interview feedback page
│
└── diagram-export-11-18-2025-2_21_55-PM.png  # Architecture diagram
```

## 🔌 API Endpoints

### Authentication

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | Landing page |
| `/home` | GET | Yes | User dashboard |
| `/logout` | GET/POST | Yes | Clear session and logout |
| `/api/auth-status` | GET | Yes | Check authentication status |
| `/api/auth-check` | GET | No | Verify if user is logged in |

### Interview Management

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/upload_resume_voice` | POST | Yes | Upload resume and start voice interview |
| `/avatar` | GET | Yes | Voice interview page with avatar |
| `/api/generate_first_question` | POST | Yes | Generate initial interview question |
| `/api/voice_response` | POST | Yes | Submit voice answer and get next question |
| `/interview_summary/<session_id>` | GET | Yes | View interview summary |
| `/new_chat` | GET | Yes | Start new interview session |

### Session Management

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/chat_sessions` | GET | Yes | Get all user's interview sessions |
| `/delete_session/<session_id>` | DELETE | Yes | Delete an interview session |

### Debug Endpoints (Development Only)

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/debug/jwt` | GET | No | Inspect JWT token contents |

## 🔄 How It Works

### Interview Flow

1. **Resume Upload & Processing**
   - User uploads PDF resume
   - Resume is encoded to base64 and stored in Supabase
   - New chat session is created with empty question/answer arrays

2. **Session Initialization**
   - When avatar loads, frontend requests first question
   - Backend sends resume PDF to Gemini with initial system prompt
   - Gemini generates contextual first question based on resume
   - Question is stored in database and returned to frontend

3. **Conversation Loop**
   ```
   User Answer → Deepgram (Speech-to-Text) → Backend
   ↓
   Add to Session History
   ↓
   Gemini (with PDF + Full Context) → Generate Next Question
   ↓
   Store in Database → HeyGen (Text-to-Speech) → Avatar Speaks
   ```

4. **Context Management**
   - Gemini maintains full conversation history in memory
   - Resume PDF sent only once at start (saved in session)
   - Each user answer is added to conversation before next question
   - Questions become progressively more challenging based on responses

5. **Summary Generation**
   - User completes interview and navigates to summary
   - Backend sends PDF + full Q&A history to Gemini
   - Gemini generates comprehensive performance analysis
   - Summary saved to database for future reference

### AI Strategy

- **Gemini 2.5 Flash Model**: Fast, cost-effective, supports multimodal input (PDF + text)
- **Session-Based Context**: Maintains conversation state across multiple turns
- **Progressive Difficulty**: Questions adapt based on candidate's responses
- **No Real-time Feedback**: Avatar only asks questions; feedback provided in summary

### Security Features

- **Clerk JWT Authentication**: Secure token-based authentication
- **Session Management**: Flask sessions for user state
- **Service Role Keys**: Server-side Supabase operations with elevated permissions
- **Input Validation**: Secure filename handling and file size limits (16MB)
- **Environment Variables**: Sensitive credentials stored securely

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is for educational and portfolio purposes.

## 🙏 Acknowledgments

- **Google Gemini** for powerful AI capabilities
- **HeyGen** for realistic avatar technology
- **Deepgram** for accurate speech recognition
- **Clerk** for seamless authentication
- **Supabase** for robust backend infrastructure

## 📧 Contact

For questions or feedback, please open an issue in the repository.

---

**Built with ❤️ by Dhruv Shah**
