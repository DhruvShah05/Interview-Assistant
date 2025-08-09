# email_config.py - Create this file to customize all email settings

class EmailConfig:
    """Configuration for email appearance and content"""

    # Company/App Information
    APP_NAME = "Intervu.ai"
    APP_TAGLINE = "AI-Powered Interview Assistant"
    COMPANY_NAME = "Intervu.ai"
    SUPPORT_EMAIL = "support@intervu.ai"
    WEBSITE_URL = "https://your-domain.com"

    # Email Styling
    BRAND_COLORS = {
        "primary": "#667eea",
        "secondary": "#764ba2",
        "accent": "#007bff",
        "success": "#28a745",
        "warning": "#ffc107",
        "danger": "#dc3545"
    }

    # Code Expiration Times (in minutes)
    VERIFICATION_CODE_EXPIRY = 10
    LOGIN_CODE_EXPIRY = 10
    PASSWORD_RESET_EXPIRY = 15

    # Email Content Customization
    EMAIL_MESSAGES = {
        "registration": {
            "greeting": "Welcome to {app_name}",
            "message": "Thank you for signing up! To complete your registration, please verify your email address with the code below:",
            "action_text": "verify your email and activate your account"
        },
        "login": {
            "greeting": "Secure Login Verification",
            "message": "Someone is trying to sign in to your {app_name} account. Please use the verification code below to complete your login:",
            "action_text": "complete your secure login"
        },
        "password_reset": {
            "greeting": "Password Reset Request",
            "message": "We received a request to reset your {app_name} account password. Use the code below to create a new password:",
            "action_text": "reset your password securely"
        },
        "welcome": {
            "greeting": "Welcome aboard! 🚀",
            "message": "Your {app_name} account is now active and ready to use.",
            "features": [
                "📄 Upload your resume for personalized interview questions",
                "🎯 Practice with industry-specific questions",
                "🎤 Try our voice interview mode with AI avatars",
                "📊 Get detailed feedback and performance summaries",
                "💾 Save and review your interview sessions"
            ]
        }
    }

    # Security Messages
    SECURITY_NOTICES = {
        "code_expiry": "This code expires in {minutes} minutes",
        "no_share": "Never share this code with anyone",
        "ignore_if_not_you": "If you didn't request this, please ignore this email",
        "password_unchanged": "Your current password remains unchanged until you complete the reset"
    }

    # Social Media Links (optional)
    SOCIAL_LINKS = {
        "twitter": "https://twitter.com/intervu_ai",
        "linkedin": "https://linkedin.com/company/intervu-ai",
        "github": "https://github.com/intervu-ai"
    }

    @classmethod
    def get_gradient_css(cls):
        """Get CSS gradient for email header"""
        return f"background: linear-gradient(135deg, {cls.BRAND_COLORS['primary']} 0%, {cls.BRAND_COLORS['secondary']} 100%);"

    @classmethod
    def get_button_css(cls):
        """Get CSS for email buttons"""
        return f"background-color: {cls.BRAND_COLORS['accent']}; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block; margin: 10px 0;"


# email_sender.py - Enhanced email sending functionality
from flask_mail import Message
from email_config import EmailConfig
from email_templates import EmailTemplates


class EmailSender:
    """Enhanced email sender with customization options"""

    def __init__(self, mail_instance):
        self.mail = mail_instance
        self.config = EmailConfig()

    def send_verification_email(self, email, code, name="", purpose="registration"):
        """Send verification email with custom styling"""
        try:
            html_content, subject = EmailTemplates.verification_email(name if name else "there", code, purpose)

            msg = Message(
                subject=subject,
                recipients=[email],
                html=html_content,
                sender=(self.config.APP_NAME, self.config.SUPPORT_EMAIL)
            )

            self.mail.send(msg)
            return True
        except Exception as e:
            print(f"Error sending verification email: {e}")
            return False

    def send_password_reset_email(self, email, code, name=""):
        """Send password reset email"""
        try:
            html_content, subject = EmailTemplates.password_reset_email(name if name else "there", code)

            msg = Message(
                subject=subject,
                recipients=[email],
                html=html_content,
                sender=(self.config.APP_NAME, self.config.SUPPORT_EMAIL)
            )

            self.mail.send(msg)
            return True
        except Exception as e:
            print(f"Error sending password reset email: {e}")
            return False

    def send_welcome_email(self, email, name=""):
        """Send welcome email after verification"""
        try:
            html_content, subject = EmailTemplates.welcome_email(name if name else "there")

            msg = Message(
                subject=subject,
                recipients=[email],
                html=html_content,
                sender=(self.config.APP_NAME, self.config.SUPPORT_EMAIL)
            )

            self.mail.send(msg)
            return True
        except Exception as e:
            print(f"Error sending welcome email: {e}")
            return False

    def send_custom_email(self, email, subject, html_content, name=""):
        """Send custom email with base template"""
        try:
            full_html, full_subject = EmailTemplates.custom_email(name, subject, html_content)

            msg = Message(
                subject=full_subject,
                recipients=[email],
                html=full_html,
                sender=(self.config.APP_NAME, self.config.SUPPORT_EMAIL)
            )

            self.mail.send(msg)
            return True
        except Exception as e:
            print(f"Error sending custom email: {e}")
            return False