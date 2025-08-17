# AI-Powered Rural Healthcare

A web application that provides medical assistance to rural communities in their native Indian languages.

## Features

- User Authentication (Mobile Number + Password)
- Chatbot for Medical Conversations
- Medical Jargon Simplification
- Medical Text Translation
- Speech-to-Text and Text-to-Speech Support
- 30-day Chat History
- Profile Management

## Project Structure

```
.
├── backend/          # FastAPI Backend
│   ├── main.py      # Main FastAPI application
│   ├── models.py    # Database models
│   └── database.py  # Database configuration
├── frontend/        # React Frontend
│   ├── src/
│   │   ├── components/
│   │   └── pages/
│   └── package.json
└── requirements.txt # Backend dependencies
```

## Setup Instructions

### Backend Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the FastAPI server:
```bash
uvicorn backend.main:app --reload
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm start
```

## Database

The application uses SQLite for user authentication and chat history storage. MongoDB is used for temporary chat history storage (30 days).

## API Endpoints

- `/token` - User authentication
- `/users/` - User registration
- `/chat/` - Process chat messages
- `/chat/history` - Get chat history
- `/profile/` - User profile management

## Security

- JWT-based authentication
- Password hashing
- Rate limiting
- Input validation

## Future Enhancements

1. Implement TinyLlama model for chatbot responses
2. Integrate NLLB-200 for translations
3. Add more language support
4. Implement RLHF for translation improvements
5. Add more medical jargon simplification features

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is licensed under the MIT License.
