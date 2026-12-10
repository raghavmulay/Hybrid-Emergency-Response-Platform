# Gunicorn configuration file
import os

# Bind to PORT environment variable from Render
bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"

# Worker processes
workers = 4

# Thread workers
threads = 2

# Logging
accesslog = "-"
errorlog = "-"

# Worker timeout (Render requires 30s+)
timeout = 120

# Keep alive
keepalive = 2

# Capture output
capture_output = True

# Enable auto-reload for development (disable in production)
reload = False
