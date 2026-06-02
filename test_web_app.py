import os
os.environ['AI_PROVIDER'] = 'deepseek'

# Test importing the web app module without running it
import sys
from pathlib import Path

project_root = Path('.')
sys.path.insert(0, str(project_root))

try:
    import web_app
    print('OK Web application module loads successfully')
    print('OK Ready to start the web interface')
    print()
    print('To start: python web_app.py')
    print('Then visit: http://localhost:5001')
except Exception as e:
    print(f'ERROR Loading web app: {e}')