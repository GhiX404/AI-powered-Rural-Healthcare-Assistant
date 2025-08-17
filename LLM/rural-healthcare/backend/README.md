# Rural Healthcare AI Assistant - Backend

A FastAPI-based backend service that provides an AI-powered healthcare assistant for rural communities using the TinyLlama model.

## Features

- **TinyLlama Model Integration**: Uses TinyLlama-1.1B-Chat-v1.0 for natural language processing
- **Intent Classification**: Automatically classifies user inputs into Q&A, symptom description, or simplification requests
- **Contextual Prompts**: Builds appropriate prompts based on user intent
- **RESTful API**: Clean API endpoints for chat functionality
- **Health Monitoring**: Built-in health check endpoints
- **CORS Support**: Configured for frontend integration

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Model Setup

The application will automatically download the TinyLlama model from HuggingFace on first run. Alternatively, you can:

1. Download the model manually to `models/tinyllama/` directory
2. Update the `model_path` in `main.py` to point to your local model

### 3. Run the Server

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Health Check
- **GET** `/health` - Check server and model status

### Chat
- **POST** `/chat` - Main chat endpoint
  - Request body: `{"message": "your message", "user_id": "optional_user_id"}`
  - Response: `{"response": "ai_response", "intent": "qna|symptom|simplify", "status": "success"}`

### Model Management
- **POST** `/reload-model` - Reload the model (useful for updates)

### Root
- **GET** `/` - Basic server information

## Intent Classification

The system automatically classifies user inputs into three categories:

1. **Q&A** (`qna`): Questions starting with "what is", "how to", "why", etc.
2. **Symptom** (`symptom`): Default category for describing health symptoms
3. **Simplify** (`simplify`): Requests to explain medical terms in simple language

## Model Configuration

The TinyLlama model is configured with:
- **Max tokens**: 150
- **Temperature**: 0.8
- **Top-p**: 0.95
- **Repetition penalty**: 1.1
- **Device**: Auto-detection (CPU/GPU)

## Development

### Environment Variables
- Set `CUDA_VISIBLE_DEVICES` to control GPU usage
- Set `TRANSFORMERS_CACHE` to specify model cache directory

### Logging
The application uses Python's logging module with INFO level by default. Check console output for model loading and request processing logs.

## Troubleshooting

### Model Loading Issues
1. Ensure sufficient disk space for model download (~2GB)
2. Check internet connection for initial download
3. Verify CUDA installation if using GPU

### Memory Issues
1. Use CPU-only mode by setting `device_map="cpu"`
2. Reduce `max_new_tokens` in generation parameters
3. Consider using model quantization

### API Issues
1. Check CORS configuration for frontend integration
2. Verify request format matches Pydantic models
3. Check server logs for detailed error messages

## Production Deployment

For production deployment:

1. Update CORS origins in `main.py`
2. Set up proper logging configuration
3. Use a production WSGI server like Gunicorn
4. Implement rate limiting and authentication
5. Set up monitoring and health checks

## License

This project is part of the Rural Healthcare AI Assistant system. 