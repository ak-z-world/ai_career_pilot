import os
import base64
import mimetypes
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from langchain.tools import tool
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

class GmailExecutionTool:
    SCOPES = ['https://www.googleapis.com/auth/gmail.send']

    @staticmethod
    def _get_gmail_service():
        creds = None
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', GmailExecutionTool.SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', GmailExecutionTool.SCOPES)
                creds = flow.run_local_server(port=0)
            with open('token.json', 'w') as token:
                token.write(creds.to_json())
        return build('gmail', 'v1', credentials=creds)

    @tool("Send out application via Gmail API securely")
    def send_application_email(data_string: str) -> str:
        """Sends an email using the Google Gmail API. 
        Expects a string format parsed by commas or pipes containing: to_email|subject|body_text|file_path
        """
        try:
            parts = data_string.split('|')
            if len(parts) < 3:
                return "Error: Invalid data string format provided to Gmail execution tool."
            
            to_email = parts[0].strip()
            subject = parts[1].strip()
            body_text = parts[2].strip()
            file_path = parts[3].strip() if len(parts) > 3 else None

            service = GmailExecutionTool._get_gmail_service()
            message = MIMEMultipart()
            message['to'] = to_email
            message['subject'] = subject
            
            message.attach(MIMEText(body_text, 'plain'))

            if file_path and os.path.exists(file_path):
                content_type, encoding = mimetypes.guess_type(file_path)
                if content_type is None or encoding is not None:
                    content_type = 'application/octet-stream'
                main_type, sub_type = content_type.split('/', 1)
                
                with open(file_path, 'rb') as f:
                    attachment = MIMEBase(main_type, sub_type)
                    attachment.set_payload(f.read())
                
                encoders.encode_base64(attachment)
                attachment.add_header('Content-Disposition', 'attachment', filename=os.path.basename(file_path))
                message.attach(attachment)

            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            send_status = service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
            
            return f"Success! Message dispatched successfully. Message ID: {send_status.get('id')}"
        except Exception as e:
            return f"Failed executing Gmail automation API: {str(e)}"