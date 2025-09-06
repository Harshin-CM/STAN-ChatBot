"""
WSGI config for STAN Chatbot.

This module contains the WSGI application used by the production server.
It exposes the WSGI callable as a module-level variable named ``application``.
"""

import os
from dotenv import load_dotenv
from app import create_app

# Load environment variables from .env file
load_dotenv()

# Create application instance
app = create_app()

# Expose the application for WSGI servers
application = app

if __name__ == "__main__":
    # This block is for development only
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_ENV") == "development")
