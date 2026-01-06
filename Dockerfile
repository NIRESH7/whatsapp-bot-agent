# Use official Python image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose port (Hugging Face uses 7860 by default)
EXPOSE 7860

# Run the app
# Note: We hardcode port 7860 for Hugging Face Spaces
CMD ["uvicorn", "whatsapp_bot:app", "--host", "0.0.0.0", "--port", "7860"]
