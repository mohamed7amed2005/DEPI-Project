import os
from app import create_app
from app.database.db import db

app = create_app()

if __name__ == '__main__':
    # Initialize the database and create tables if they do not exist
    with app.app_context():
        db.create_all()
        print("SQLite Database initialized and tables verified.")
    
    # Run the server on port 5000 in debug mode
    app.run(host='0.0.0.0', port=5000, debug=True)
