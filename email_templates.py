# email_templates.py - Create this new file for email customization

from flask_mail import Message
from datetime import datetime


class EmailTemplates:
    """Email template manager for Intervu.ai"""

    @staticmethod
    def get_base_html_template():
        """Base HTML template for all emails"""
        return """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{subject}</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    margin: 0;
                    padding: 0;
                    background-color: #f5f5f5;
                }}
                .container {{
                    max-width: 600px;
                    margin: 20px auto;
                    background-color: white;
                    border-radius: 12px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                    overflow: hidden;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px 20px;
                    text-align: center;
                }}
                .logo {{
                    font-size: 28px;
                    font-weight: bold;
                    margin-bottom: 5px;
                }}
                .subtitle {{
                    font-size: 14px;
                    opacity: 0.9;
                }}
                .content {{
                    padding: 40px 30px;
                }}
                .code-box {{
                    background-color: #f8f9fa;
                    border: 2px dashed #dee2e6;
                    border-radius: 8px;
                    padding: 20px;
                    text-align: center;
                    margin: 20px 0;
                }}
                .code {{
                    font-size: 32px;
                    font-weight: bold;
                    color: #495057;
                    letter-spacing: 8px;
                    font-family: 'Courier New', monospace;
                }}
                .footer {{
                    background-color: #f8f9fa;
                    padding: 20px 30px;
                    text-align: center;
                    color: #6c757d;
                    font-size: 12px;
                }}
                .button {{
                    display: inline-block;
                    padding: 12px 24px;
                    background-color: #007bff;
                    color: white;
                    text-decoration: none;
                    border-radius: 6px;
                    margin: 10px 0;
                }}
                .warning {{
                    background-color: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
                .success {{
                    background-color: #d4edda;
                    border-left: 4px solid #28a745;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="logo">Intervu.ai</div>
                    <div class="subtitle">AI-Powered Interview Assistant</div>
                </div>
                <div class="content">
                    {content}
                </div>
                <div class="footer">
                    <p>© {year} Intervu.ai. All rights reserved.</p>
                    <p>This email was sent to help secure your account. If you didn't request this, please ignore this email.</p>
                    <p><a href="#" style="color: #6c757d;">Unsubscribe</a> | <a href="#" style="color: #6c757d;">Privacy Policy</a></p>
                </div>
            </div>
        </body>
        </html>
        """

    @staticmethod
    def verification_email(name, code, purpose="registration"):
        """Generate email verification template"""
        if purpose == "registration":
            subject = "Welcome to Intervu.ai - Verify Your Email"
            greeting = f"Welcome to Intervu.ai, {name}!"
            message = "Thank you for signing up! To complete your registration, please verify your email address with the code below:"
            action = "verify your email and activate your account"
        else:  # login
            subject = "Intervu.ai - Login Verification Code"
            greeting = f"Hello {name},"
            message = "Someone is trying to sign in to your Intervu.ai account. Please use the verification code below to complete your login:"
            action = "complete your secure login"

        content = f"""
        <h1 style="color: #333; margin-bottom: 20px;">{greeting}</h1>
        <p style="color: #555; font-size: 16px; margin-bottom: 20px;">{message}</p>

        <div class="code-box">
            <div class="code">{code}</div>
        </div>

        <p style="color: #555; font-size: 14px; text-align: center; margin: 20px 0;">
            Use this code to {action}
        </p>

        <div class="warning">
            <strong>Security Notice:</strong><br>
            • This code expires in <strong>10 minutes</strong><br>
            • Never share this code with anyone<br>
            • If you didn't request this, please ignore this email
        </div>

        <p style="color: #555; font-size: 14px; margin-top: 30px;">
            Need help? Contact our support team or visit our help center.
        </p>
        """

        return EmailTemplates.get_base_html_template().format(
            subject=subject,
            content=content,
            year=datetime.now().year
        ), subject

    @staticmethod
    def password_reset_email(name, code):
        """Generate password reset email template"""
        subject = "Intervu.ai - Password Reset Code"

        content = f"""
        <h1 style="color: #333; margin-bottom: 20px;">Password Reset Request</h1>
        <p style="color: #555; font-size: 16px; margin-bottom: 20px;">
            Hello {name}, we received a request to reset your Intervu.ai account password.
        </p>

        <div class="code-box">
            <div class="code">{code}</div>
        </div>

        <p style="color: #555; font-size: 14px; text-align: center; margin: 20px 0;">
            Use this code to reset your password
        </p>

        <div class="warning">
            <strong>Security Notice:</strong><br>
            • This code expires in <strong>15 minutes</strong><br>
            • If you didn't request this reset, please ignore this email<br>
            • Your current password remains unchanged until you complete the reset
        </div>

        <p style="color: #555; font-size: 14px; margin-top: 30px;">
            If you're having trouble, contact our support team for assistance.
        </p>
        """

        return EmailTemplates.get_base_html_template().format(
            subject=subject,
            content=content,
            year=datetime.now().year
        ), subject

    @staticmethod
    def welcome_email(name):
        """Generate welcome email after successful verification"""
        subject = "🎉 Welcome to Intervu.ai - Your Account is Ready!"

        content = f"""
        <h1 style="color: #333; margin-bottom: 20px;">Welcome aboard, {name}! 🚀</h1>

        <div class="success">
            <strong>Account Successfully Created!</strong><br>
            Your Intervu.ai account is now active and ready to use.
        </div>

        <p style="color: #555; font-size: 16px; margin-bottom: 20px;">
            You're all set to start practicing interviews with our AI-powered assistant. Here's what you can do:
        </p>

        <ul style="color: #555; font-size: 14px; line-height: 1.8; margin-bottom: 20px;">
            <li>📄 Upload your resume for personalized interview questions</li>
            <li>🎯 Practice with industry-specific questions</li>
            <li>🎤 Try our voice interview mode with AI avatars</li>
            <li>📊 Get detailed feedback and performance summaries</li>
            <li>💾 Save and review your interview sessions</li>
        </ul>

        <div style="text-align: center; margin: 30px 0;">
            <a href="https://your-domain.com/home" class="button" style="color: white; text-decoration: none;">
                Start Your First Interview
            </a>
        </div>

        <p style="color: #555; font-size: 14px;">
            <strong>Pro Tips:</strong><br>
            • Upload a comprehensive resume for better question targeting<br>
            • Practice regularly to build confidence<br>
            • Review your feedback to identify improvement areas
        </p>
        """

        return EmailTemplates.get_base_html_template().format(
            subject=subject,
            content=content,
            year=datetime.now().year
        ), subject

    @staticmethod
    def custom_email(recipient_name, subject, content_html):
        """Create custom email with base template"""
        return EmailTemplates.get_base_html_template().format(
            subject=subject,
            content=content_html,
            year=datetime.now().year
        ), subject