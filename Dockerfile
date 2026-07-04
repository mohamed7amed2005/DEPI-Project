FROM python:3.10-slim

# Set the working directory
WORKDIR /app

# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Hugging Face Spaces runs as user 1000. 
# We give read/write permissions to the /app folder so SQLite can create the instance/ folder and the database file.
RUN chmod -R 777 /app

# Expose port 7860 which is required by Hugging Face Spaces
EXPOSE 7860

# Run the app using Gunicorn
CMD ["gunicorn", "-b", "0.0.0.0:7860", "run:app"]
