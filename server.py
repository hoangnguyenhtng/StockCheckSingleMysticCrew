from waitress import serve
from app import app, db
with app.app_context():
    db.create_all()
serve(app, host="0.0.0.0", port=5000)
