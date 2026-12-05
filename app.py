"""
Arcana Proxy: starts the web app.

Settings are in config.py, the code is in the arcana/ package.
Run with `python app.py`, or behind a WSGI server: `gunicorn -w 2 --threads 8 app:app`.

Made by 1775
"""
import config
from arcana.factory import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
