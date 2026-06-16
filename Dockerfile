# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set the working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --upgrade pip

# Copy everything from the current directory to /app
COPY . /app/

# Install requirements
RUN pip install --no-cache-dir -r requirements.txt

# List files to verify (for debugging in logs)
RUN ls -la /app

# Command to run the bot using absolute path
CMD ["python", "/app/bot.py"]
