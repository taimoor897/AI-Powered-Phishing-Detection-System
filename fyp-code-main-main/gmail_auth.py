import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

# Read scope from .env or fallback to modify
SCOPES = [os.getenv('GMAIL_SCOPE', 'https://www.googleapis.com/auth/gmail.modify')]

def get_gmail_service():
    """
    Authenticates the user and returns a Gmail API service object.
    Saves token.json for future reuse.
    """
    creds = None

    # Load token if available
    if os.path.exists('token.json'):
        with open('token.json', 'rb') as token_file:
            creds = pickle.load(token_file)

    # If not valid, refresh or prompt again
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)

        # Save credentials for next run
        with open('token.json', 'wb') as token_file:
            pickle.dump(creds, token_file)

    # Build Gmail API service
    service = build('gmail', 'v1', credentials=creds)
    return service

if __name__ == "__main__":
    service = get_gmail_service()
    print("✅ Gmail authentication successful! You can now poll emails.")
