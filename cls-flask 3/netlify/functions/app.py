"""
Netlify Serverless Function Handler
This file wraps the Flask app so Netlify can run it as a serverless function.
You do not need to edit this file.
"""
import os
import sys

# Point Python to the project root so `import app` finds app.py
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Change working directory so Flask finds the templates/ folder
os.chdir(project_root)

import serverless_wsgi
from app import app  # imports the Flask app from app.py in the project root


def handler(event, context):
    """Netlify calls this function for every HTTP request."""
    return serverless_wsgi.handle_request(app, event, context)
