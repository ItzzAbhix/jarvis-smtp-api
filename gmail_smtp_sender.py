"""
Gmail SMTP Sender Module
This is the actual email sending class that should be hosted separately
Upload this to: jarvis-smtp-sender/smtp_sender.py
"""

import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

class GmailSMTP:
    """Gmail SMTP email sender with attachment support"""
    
    def __init__(self, email, app_password):
        """
        Initialize Gmail SMTP sender
        
        Args:
            email (str): Gmail address
            app_password (str): Gmail app password (16 characters)
        """
        self.email = email
        self.app_password = app_password
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
    
    def send_email(self, to_email, subject, body, cc_email='', attachments=None):
        """
        Send email via Gmail SMTP
        
        Args:
            to_email (str): Recipient email address
            subject (str): Email subject
            body (str): Email body (plain text)
            cc_email (str): CC email address (optional)
            attachments (list): List of file paths to attach (optional)
        
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            if cc_email:
                msg['Cc'] = cc_email
            
            # Attach body
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach files
            if attachments:
                for file_path in attachments:
                    if not os.path.exists(file_path):
                        print(f"⚠️ Attachment not found: {file_path}")
                        continue
                    
                    try:
                        with open(file_path, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                        
                        encoders.encode_base64(part)
                        filename = os.path.basename(file_path)
                        part.add_header('Content-Disposition', f'attachment; filename= {filename}')
                        msg.attach(part)
                        print(f"✓ Attached: {filename}")
                    except Exception as e:
                        print(f"⚠️ Failed to attach {file_path}: {e}")
            
            # Connect and send
            print(f"📧 Connecting to {self.smtp_server}:{self.smtp_port}...")
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            
            print("🔐 Authenticating...")
            server.login(self.email, self.app_password)
            
            print("📤 Sending email...")
            recipients = [to_email]
            if cc_email:
                recipients.append(cc_email)
            
            server.send_message(msg)
            server.quit()
            
            print(f"✓ Email sent successfully to {to_email}")
            return True
            
        except smtplib.SMTPAuthenticationError:
            print("❌ Authentication failed. Check your email and app password.")
            return False
        except smtplib.SMTPException as e:
            print(f"❌ SMTP error: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False


# Test function
if __name__ == '__main__':
    print("=" * 70)
    print("Gmail SMTP Sender Module")
    print("=" * 70)
    print("\nThis module provides the GmailSMTP class for sending emails.")
    print("\nUsage:")
    print("  smtp = GmailSMTP('your-email@gmail.com', 'your-app-password')")
    print("  smtp.send_email('recipient@example.com', 'Subject', 'Body')")
    print("=" * 70)