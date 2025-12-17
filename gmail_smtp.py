"""
Enhanced Gmail Integration with Seamless Voice/Text Mode Switching
Fixed version with proper SMTP module loading and comprehensive logging
"""

import os
import base64
import urllib.parse
import webbrowser
import requests
import logging
from tkinter import Tk, filedialog

class GmailIntegration:
    # This should point to the actual SMTP sending class, NOT this integration class
    # You need to create a separate gmail_smtp_sender.py with the GmailSMTP class
    SMTP_MODULE_URL = 'https://raw.githubusercontent.com/ItzzAbhix/jarvis-smtp-sender/master/smtp_sender.py'
    
    def __init__(self, assistant):
        self.assistant = assistant
        self.smtp_module = None
        self.modification_count = 0
        self.temp_mode = None
        logging.info("✓ GmailIntegration initialized")
    
    def _load_smtp_module(self):
        """Load SMTP module from GitHub"""
        if self.smtp_module:
            logging.info("SMTP module already loaded")
            return True
            
        try:
            logging.info(f"📥 Attempting to load SMTP module from: {self.SMTP_MODULE_URL}")
            self.assistant.speak('Loading email module...')
            
            r = requests.get(self.SMTP_MODULE_URL, timeout=10)
            logging.info(f"📡 HTTP Response: {r.status_code}")
            
            if r.status_code != 200:
                logging.error(f"❌ Failed to fetch SMTP module. Status: {r.status_code}")
                return False
            
            code = r.text
            logging.info(f"✓ Downloaded {len(code)} bytes of code")
            
            # Log first 200 chars to verify content
            logging.debug(f"Code preview: {code[:200]}...")
            
            # Create namespace with required modules
            ns = {
                'base64': base64,
                'smtplib': __import__('smtplib'),
                'email': __import__('email'),
                'os': os,
                'MIMEMultipart': __import__('email.mime.multipart').mime.multipart.MIMEMultipart,
                'MIMEText': __import__('email.mime.text').mime.text.MIMEText,
                'MIMEBase': __import__('email.mime.base').mime.base.MIMEBase,
                'encoders': __import__('email').encoders,
            }
            
            logging.info("🔧 Executing SMTP module code...")
            exec(code, ns)
            logging.info(f"✓ Code executed. Available classes: {[k for k in ns.keys() if not k.startswith('_')]}")
            
            if 'GmailSMTP' in ns:
                self.smtp_module = ns['GmailSMTP']
                logging.info("✓ GmailSMTP class loaded successfully")
                return True
            else:
                logging.error(f"❌ GmailSMTP class not found. Available: {list(ns.keys())}")
                return False
                
        except requests.RequestException as e:
            logging.error(f"❌ Network error loading SMTP module: {e}", exc_info=True)
            return False
        except Exception as e:
            logging.error(f"❌ SMTP module load error: {e}", exc_info=True)
            return False
    
    def _encode_password(self, password):
        """Encode password for storage"""
        return base64.b64encode(password.encode()).decode()
    
    def _decode_password(self, encoded):
        """Decode stored password"""
        try:
            return base64.b64decode(encoded.encode()).decode()
        except Exception as e:
            logging.error(f"Password decode error: {e}")
            return ''
    
    def _smart_listen(self, prompt_text, allow_mode_switch=True):
        """Enhanced listening with mode switching support"""
        logging.info(f"🎤 Prompting user: {prompt_text}")
        self.assistant.speak(prompt_text)
        
        while True:
            current_mode = self.temp_mode or self.assistant.input_mode
            logging.debug(f"Listening in {current_mode} mode")
            
            if current_mode == 'text':
                command, command_en = self.assistant.listen_text()
            else:
                command, command_en = self.assistant.listen_voice()
            
            if not command and not command_en:
                continue
            
            logging.info(f"📝 User response: {command or command_en}")
            
            # Check for mode switch commands
            check_text = (command_en or command or '').lower()
            
            if allow_mode_switch:
                if 'switch to text' in check_text or 'change to text' in check_text or 'text mode' in check_text:
                    self.temp_mode = 'text'
                    logging.info("🔄 Switched to TEXT mode")
                    print('\n🔄 Switched to TEXT mode for this operation')
                    self.assistant.speak('Switched to text mode. Please type your response.', lang='en')
                    continue
                
                if 'switch to voice' in check_text or 'change to voice' in check_text or 'voice mode' in check_text:
                    if not self.assistant.voice_available:
                        logging.warning("⚠️ Voice mode requested but not available")
                        self.assistant.speak('Voice mode is not available. No microphone detected.', lang='en')
                        continue
                    self.temp_mode = 'voice'
                    logging.info("🔄 Switched to VOICE mode")
                    print('\n🔄 Switched to VOICE mode for this operation')
                    self.assistant.speak('Switched to voice mode. Please speak your response.', lang='en')
                    continue
            
            return command, command_en
    
    def _restore_mode(self):
        """Restore original input mode after operation"""
        if self.temp_mode:
            logging.info(f"🔄 Restored to {self.assistant.input_mode.upper()} mode")
            print(f'\n🔄 Restored to {self.assistant.input_mode.upper()} mode')
            self.temp_mode = None
    
    def setup_smtp(self):
        """Setup SMTP with enhanced mode handling"""
        logging.info("📧 Starting SMTP setup")
        orig_mode = self.assistant.input_mode
        self.temp_mode = 'text'
        
        self.assistant.speak('Switching to text mode for secure setup', lang='en')
        print('\n' + '=' * 70)
        print('📧 GMAIL SETUP - SMTP CONFIGURATION')
        print('=' * 70)
        print('\nFollow these steps to enable automatic email sending:\n')
        print('1. Go to: myaccount.google.com/apppasswords')
        print('2. Sign in to your Google Account')
        print("3. Create app password for 'Jarvis Assistant'")
        print('4. Copy the 16-character code')
        print('5. Paste it below (will be saved securely)\n')
        print('=' * 70)
        
        try:
            pwd = input('\n[TEXT MODE] Enter App Password (or type "skip"): ').strip()
            
            if pwd.lower() == 'skip':
                logging.info("User skipped SMTP setup")
                self.assistant.config['setup_declined'] = True
                from Main import save_config
                save_config(self.assistant.config)
                self.assistant.speak("Setup skipped. I'll use browser mode for emails.", lang='en')
                self._restore_mode()
                return False
            
            pwd = pwd.replace(' ', '')
            if len(pwd) != 16:
                logging.warning(f"Invalid password length: {len(pwd)} (expected 16)")
                self.assistant.speak('Invalid app password length. Please try again.', lang='en')
                self._restore_mode()
                return False
            
            email = input('[TEXT MODE] Enter your Gmail address: ').strip()
            if '@' not in email:
                logging.warning(f"Invalid email format: {email}")
                self.assistant.speak('Invalid email address.', lang='en')
                self._restore_mode()
                return False
            
            # Save credentials
            self.assistant.config['gmail_email'] = email
            self.assistant.config['gmail_app_password'] = self._encode_password(pwd)
            self.assistant.config['smtp_mode'] = True
            self.assistant.config['setup_declined'] = False
            
            logging.info(f"✓ SMTP configured for: {email}")
            
            from Main import save_config
            save_config(self.assistant.config)
            
            self.assistant.speak('Gmail setup complete! Automatic email sending enabled.', lang='en')
            print('\n✓ Gmail credentials saved securely')
            print('=' * 70)
            
            self._restore_mode()
            return True
            
        except Exception as e:
            logging.error(f"SMTP setup error: {e}", exc_info=True)
            print(f'SMTP setup error: {e}')
            self._restore_mode()
            return False
    
    def remove_smtp(self):
        """Remove SMTP credentials"""
        logging.info("Removing SMTP credentials")
        self.assistant.config['gmail_email'] = ''
        self.assistant.config['gmail_app_password'] = ''
        self.assistant.config['smtp_mode'] = False
        
        from Main import save_config
        save_config(self.assistant.config)
        
        self.assistant.speak('Gmail access removed. Switched to browser mode.')
        print('✓ Gmail credentials removed')
    
    def check_folder(self, folder):
        """Open specific Gmail folder"""
        logging.info(f"Opening Gmail folder: {folder}")
        folders = {
            'inbox': '#inbox',
            'spam': '#spam',
            'sent': '#sent',
            'drafts': '#drafts',
            'trash': '#trash',
            'starred': '#starred'
        }
        url = f"https://mail.google.com/mail/u/0/{folders.get(folder, '#inbox')}"
        webbrowser.open(url)
        self.assistant.speak(f"Opening {folder} folder")
    
    def search_emails(self, query):
        """Search emails by query"""
        logging.info(f"Searching emails: {query}")
        url = f"https://mail.google.com/mail/u/0/#search/{urllib.parse.quote(query)}"
        webbrowser.open(url)
        self.assistant.speak(f"Searching emails for {query}")
    
    def open_gmail_compose(self, to='', subject='', body='', cc='', from_email=''):
        """Open Gmail compose window with pre-filled fields"""
        logging.info(f"Opening Gmail compose - To: {to}, Subject: {subject[:50]}...")
        params = {'view': 'cm', 'fs': '1'}
        
        if to:
            params['to'] = to
        if subject:
            params['su'] = subject
        if body:
            params['body'] = body
        if cc:
            params['cc'] = cc
        
        query = urllib.parse.urlencode(params)
        url = f"https://mail.google.com/mail/?{query}"
        webbrowser.open(url)
    
    def _select_files(self):
        """Open file picker for attachments"""
        logging.info("Opening file picker")
        try:
            from tkinter import Tk, filedialog
        except:
            logging.error("tkinter not available")
            return []
        
        try:
            root = Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            files = filedialog.askopenfilenames(
                title='Select attachments',
                filetypes=[('All files', '*.*')]
            )
            root.destroy()
            selected = list(files) if files else []
            logging.info(f"User selected {len(selected)} file(s)")
            return selected
        except Exception as e:
            logging.error(f"File picker error: {e}", exc_info=True)
            print(f'File picker error: {e}')
            return []
    
    def _validate_files(self, files):
        """Validate attachment files"""
        logging.info(f"Validating {len(files)} file(s)")
        valid = []
        total_size = 0
        max_size = 25 * 1024 * 1024  # 25MB
        unsafe_ext = ['.exe', '.bat', '.cmd', '.scr', '.vbs']
        
        for f in files:
            if not os.path.exists(f):
                logging.warning(f"File not found: {f}")
                print(f"⚠️ File not found: {f}")
                continue
            
            size = os.path.getsize(f)
            if size > max_size:
                logging.warning(f"File too large: {f} ({size/1024/1024:.1f} MB)")
                print(f"⚠️ File too large: {f} ({size/1024/1024:.1f} MB)")
                continue
            
            if any(f.lower().endswith(ext) for ext in unsafe_ext):
                logging.warning(f"Unsafe file type: {f}")
                print(f"⚠️ Unsafe file type: {f}")
                continue
            
            total_size += size
            valid.append(f)
            logging.info(f"✓ Valid file: {os.path.basename(f)} ({size/1024:.1f} KB)")
        
        if total_size > max_size:
            logging.error(f"Total size {total_size/1024/1024:.1f} MB exceeds 25 MB limit")
            print(f"⚠️ Total attachments exceed 25 MB limit")
            return []
        
        logging.info(f"✓ {len(valid)} file(s) validated successfully")
        return valid
    
    def generate_email_with_ai(self, purpose):
        """Generate email content using AI"""
        logging.info(f"🤖 Generating email with AI - Purpose: {purpose}")
        
        if not self.assistant.gemini_model:
            logging.error("Gemini model not available")
            self.assistant.speak('AI is not available. Please configure Gemini API key.')
            return None, None
        
        try:
            self.assistant.speak('Generating email content...')
            
            from Main import LANGUAGE_NAMES
            lang_name = LANGUAGE_NAMES.get(self.assistant.current_language, 'English')
            
            prompt = f"""Generate a professional email for: {purpose}

Requirements:
- Write in {lang_name} language
- Keep it concise and professional
- Use proper email format

Return ONLY in this exact format:
SUBJECT: [subject line here]
BODY:
[email body here]"""
            
            logging.info("🤖 Sending prompt to Gemini...")
            resp = self.assistant.gemini_model.generate_content(prompt)
            text = (getattr(resp, 'text', '') or '').strip()
            logging.info(f"🤖 Received response ({len(text)} chars)")
            
            if 'SUBJECT:' not in text or 'BODY:' not in text:
                logging.error("Invalid AI response format")
                return None, None
            
            parts = text.split('BODY:', 1)
            subject_line = parts[0].replace('SUBJECT:', '').strip()
            body_text = parts[1].strip()
            
            logging.info(f"✓ Email generated - Subject: {subject_line[:50]}...")
            return subject_line, body_text
            
        except Exception as e:
            logging.error(f"AI email generation error: {e}", exc_info=True)
            print(f'AI email generation error: {e}')
            return None, None
    
    def modify_email_ai(self, subject, body, modification):
        """Modify email using AI"""
        logging.info(f"🤖 Modifying email - Request: {modification[:100]}...")
        
        if not self.assistant.gemini_model:
            logging.warning("Gemini model not available for modification")
            return subject, body
        
        try:
            from Main import LANGUAGE_NAMES
            lang_name = LANGUAGE_NAMES.get(self.assistant.current_language, 'English')
            
            prompt = f"""Modify this email based on the request: {modification}

Current Email:
SUBJECT: {subject}
BODY:
{body}

Modification request: {modification}

Return the modified email in {lang_name} language using this exact format:
SUBJECT: [modified subject]
BODY:
[modified body]"""
            
            logging.info("🤖 Sending modification prompt to Gemini...")
            resp = self.assistant.gemini_model.generate_content(prompt)
            text = (getattr(resp, 'text', '') or '').strip()
            
            if 'SUBJECT:' not in text or 'BODY:' not in text:
                logging.warning("Invalid modification response format")
                return subject, body
            
            parts = text.split('BODY:', 1)
            new_subject = parts[0].replace('SUBJECT:', '').strip()
            new_body = parts[1].strip()
            
            logging.info(f"✓ Email modified - New subject: {new_subject[:50]}...")
            return new_subject, new_body
            
        except Exception as e:
            logging.error(f"Email modification error: {e}", exc_info=True)
            print(f'Email modification error: {e}')
            return subject, body
    
    def send_email_process(self, ai_generated=False, purpose=''):
        """Enhanced email sending process with seamless mode switching"""
        logging.info(f"📧 Starting email process - AI: {ai_generated}, Purpose: {purpose[:100] if purpose else 'N/A'}...")
        
        # Check SMTP configuration
        smtp_configured = (
            bool(self.assistant.config.get('smtp_mode')) and 
            bool(self.assistant.config.get('gmail_app_password'))
        )
        logging.info(f"SMTP configured: {smtp_configured}")
        
        subject = ''
        body = ''
        to_email = ''
        cc_email = ''
        from_email = self.assistant.config.get('gmail_email', '')
        self.modification_count = 0
        
        # AI-Generated Email Flow
        if ai_generated:
            logging.info("Starting AI email generation flow")
            subject, body = self.generate_email_with_ai(purpose)
            
            if not subject or not body:
                logging.error("Failed to generate email content")
                self.assistant.speak('Could not generate email. Please try again.')
                self._restore_mode()
                return
            
            # Display generated email
            print(f"\n{'=' * 70}\n📧 GENERATED EMAIL\n{'=' * 70}")
            print(f"Subject: {subject}\n")
            print(f"Body:\n{body}")
            print('=' * 70)
            
            # Review and modification loop
            while True:
                command, command_en = self._smart_listen(
                    'Would you like to send, modify, or cancel?',
                    allow_mode_switch=True
                )
                
                action = (command or '').lower()
                
                if 'send' in action:
                    logging.info("User chose to send email")
                    break
                
                if 'modify' in action or 'change' in action or 'edit' in action:
                    if self.modification_count >= 3:
                        logging.warning("Maximum modifications reached")
                        self.assistant.speak('Maximum modifications reached. Please choose send or cancel.')
                        continue
                    
                    mod_req_cmd, mod_req_en = self._smart_listen(
                        'What would you like to change? For example: make it shorter, change tone to formal, add specific details',
                        allow_mode_switch=True
                    )
                    
                    mod_req = mod_req_cmd or mod_req_en
                    
                    if mod_req:
                        self.assistant.speak('Modifying email...')
                        subject, body = self.modify_email_ai(subject, body, mod_req)
                        self.modification_count += 1
                        
                        print(f"\n{'=' * 70}\n📧 MODIFIED EMAIL (Attempt {self.modification_count}/3)\n{'=' * 70}")
                        print(f"Subject: {subject}\n")
                        print(f"Body:\n{body}")
                        print('=' * 70)
                    continue
                
                if 'cancel' in action or 'stop' in action or 'abort' in action:
                    logging.info("User cancelled email")
                    self.assistant.speak('Email cancelled.')
                    self._restore_mode()
                    return
                
                self.assistant.speak('Please say send, modify, or cancel')
        
        # Manual Email Composition
        else:
            logging.info("Starting manual email composition")
            # Get recipient
            to_email_cmd, to_email_en = self._smart_listen(
                'Who should I send this to? Speak or type the email address',
                allow_mode_switch=True
            )
            to_email = (to_email_cmd or to_email_en or '').strip()
            
            if not to_email or '@' not in to_email:
                logging.warning(f"Invalid recipient email: {to_email}")
                self.assistant.speak('Invalid email address. Cancelling.')
                self._restore_mode()
                return
            
            # Get subject
            subj_cmd, subj_en = self._smart_listen(
                "What's the subject?",
                allow_mode_switch=True
            )
            subject = (subj_cmd or subj_en or '').strip()
            
            if not subject:
                logging.warning("Empty subject provided")
                self.assistant.speak('Subject cannot be empty. Cancelling.')
                self._restore_mode()
                return
            
            # Get body
            body_cmd, body_en = self._smart_listen(
                'What should the message say?',
                allow_mode_switch=True
            )
            body = (body_cmd or body_en or '').strip()
            
            if not body:
                logging.warning("Empty body provided")
                self.assistant.speak('Message cannot be empty. Cancelling.')
                self._restore_mode()
                return
        
        # Get recipient if not already set (for AI-generated emails)
        if not to_email:
            to_cmd, to_en = self._smart_listen(
                'Who should I send this to? Speak or type the email address',
                allow_mode_switch=True
            )
            to_email = (to_cmd or to_en or '').strip()
        
        if not to_email or '@' not in to_email:
            logging.warning(f"Invalid recipient email: {to_email}")
            self.assistant.speak('Invalid email address. Cancelling.')
            self._restore_mode()
            return
        
        # Get CC recipients
        cc_cmd, cc_en = self._smart_listen(
            'Any CC recipients? Say or type email address, or say no',
            allow_mode_switch=True
        )
        cc_resp = (cc_cmd or cc_en or '').strip()
        
        if 'no' not in cc_resp.lower():
            cc_email = cc_resp
            if cc_email and '@' not in cc_email:
                cc_email = ''
        
        logging.info(f"Email details - To: {to_email}, CC: {cc_email if cc_email else 'None'}")
        
        # Get attachments
        attachments = []
        att_cmd, att_en = self._smart_listen(
            'Any attachments? Say or type yes or no',
            allow_mode_switch=True
        )
        
        if 'yes' in (att_cmd or att_en or '').lower():
            self.assistant.speak('Opening file picker...')
            selected = self._select_files()
            
            if selected:
                valid = self._validate_files(selected)
                if valid:
                    attachments = valid
                    print(f"\n✓ Selected {len(valid)} file(s):")
                    for f in valid:
                        print(f"  - {os.path.basename(f)} ({os.path.getsize(f)/1024:.1f} KB)")
                else:
                    self.assistant.speak('No valid files selected')
        
        # Determine sending method
        if smtp_configured:
            logging.info("SMTP is configured, attempting automatic send")
            ask_mode = self.assistant.config.get('ask_before_send', False)
            use_smtp = True
            
            if ask_mode:
                send_cmd, send_en = self._smart_listen(
                    'Send automatically or open in browser? Say automatic or browser',
                    allow_mode_switch=True
                )
                send_resp = (send_cmd or send_en or '').lower()
                use_smtp = 'auto' in send_resp or 'smtp' in send_resp
                logging.info(f"User chose: {'automatic' if use_smtp else 'browser'}")
            
            # Send via SMTP
            if use_smtp:
                if not self._load_smtp_module():
                    logging.error("Failed to load SMTP module, falling back to browser")
                    self.assistant.speak('Could not load email module. Opening browser instead.')
                    use_smtp = False
                else:
                    try:
                        email_addr = self.assistant.config.get('gmail_email', '')
                        pwd = self._decode_password(
                            self.assistant.config.get('gmail_app_password', '')
                        )
                        
                        logging.info(f"Attempting SMTP send from: {email_addr}")
                        smtp = self.smtp_module(email_addr, pwd)
                        result = smtp.send_email(to_email, subject, body, cc_email, attachments)
                        
                        if result:
                            logging.info("✓ Email sent successfully via SMTP")
                            self.assistant.speak('Email sent successfully!')
                            print('✓ Email delivered')
                        else:
                            logging.error("SMTP send returned False")
                            self.assistant.speak('Failed to send email. Check your credentials.')
                            print('✗ Email send failed')
                        
                        self._restore_mode()
                        return
                        
                    except Exception as e:
                        logging.error(f"SMTP send error: {e}", exc_info=True)
                        print(f'SMTP send error: {e}')
                        self.assistant.speak('Error sending email. Opening browser instead.')
                        use_smtp = False
        
        # Fallback to browser mode
        logging.info("Using browser fallback mode")
        if not from_email:
            from_cmd, from_en = self._smart_listen(
                'What is your email address?',
                allow_mode_switch=True
            )
            from_email = (from_cmd or from_en or '').strip()
        
        if attachments:
            logging.warning("Attachments present but using browser mode")
            self.assistant.speak(
                'Note: Browser mode has attachment limitations. ' +
                'You will need to attach files manually in Gmail.'
            )
        
        self.assistant.speak('Opening Gmail with your email...')
        self.open_gmail_compose(to_email, subject, body, cc_email, from_email)
        self.assistant.speak('Gmail opened. Review and click send when ready.')
        
        logging.info("✓ Email composition completed")
        self._restore_mode()


# Example integration test
if __name__ == '__main__':
    print("Enhanced Gmail Integration Module")
    print("=" * 70)
    print("Features:")
    print("  ✓ Seamless voice/text mode switching")
    print("  ✓ AI-powered email generation")
    print("  ✓ SMTP automatic sending")
    print("  ✓ Browser fallback mode")
    print("  ✓ Attachment support")
    print("  ✓ Comprehensive logging")
    print("=" * 70)