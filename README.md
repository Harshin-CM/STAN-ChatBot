# STAN Chatbot

A human-like conversational chatbot built with Flask, Google's Gemini API, and modern web technologies. This chatbot demonstrates empathy, contextual awareness, and memory capabilities.

## Features

- **Human-like Interaction**: Natural, engaging conversations with contextual awareness
- **Conversation Memory**: Remembers past conversations and user preferences
- **Responsive UI**: Modern, clean interface that works on desktop and mobile
- **User Settings**: Customizable theme and user preferences
- **Multiple Conversations**: Easily switch between different conversation threads
- **Markdown Support**: Formatted messages with support for code blocks, links, and more

## Tech Stack

- **Backend**: Python, Flask, SQLAlchemy
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **AI**: Google's Gemini API
- **Database**: SQLite (can be easily configured to use PostgreSQL/MySQL)
- **Styling**: Custom CSS with CSS Variables for theming

## Prerequisites

- Python 3.8+
- Node.js (for frontend development, optional)
- Google Gemini API Key

## Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd stan-chatbot
   ```

2. **Create and activate a virtual environment**
   ```bash
   # On Windows
   python -m venv venv
   .\venv\Scripts\activate
   
   # On macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file in the root directory with the following content:
   ```
   # Google Gemini API Key (get from https://ai.google.dev/)
   GEMINI_API_KEY=your_gemini_api_key_here
   
   # Application Settings
   FLASK_APP=app.py
   FLASK_ENV=development
   SECRET_KEY=your-secret-key-here
   
   # Database Configuration
   DATABASE_URI=sqlite:///chatbot.db
   ```

5. **Initialize the database**
   ```bash
   flask shell
   >>> from app import db
   >>> db.create_all()
   >>> exit()
   ```

6. **Run the application**
   ```bash
   flask run
   ```

7. **Access the application**
   Open your browser and navigate to `http://localhost:5000`

## Project Structure

```
stan-chatbot/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env                  # Environment variables
├── static/               # Static files (CSS, JS, images)
│   ├── app.js            # Frontend JavaScript
│   └── styles.css        # Stylesheet
├── templates/            # HTML templates
│   └── index.html        # Main HTML file
└── chatbot.db            # SQLite database (created after first run)
```

## API Endpoints

- `POST /api/chat` - Send a message and get a response
- `GET /api/conversations` - Get list of all conversations
- `GET /api/conversation/<id>` - Get a specific conversation
- `GET|POST /api/preferences` - Get or update user preferences

## Testing

To run the test suite:

```bash
pytest
```

## Deployment

### Local Development
For local development, you can use the built-in Flask development server:

```bash
flask run
```

### Production Deployment
For production, consider using a production WSGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

You can also deploy to platforms like:
- **Render**
- **Heroku**
- **PythonAnywhere**
- **AWS Elastic Beanstalk**

## Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GEMINI_API_KEY` | Google Gemini API Key | Yes | - |
| `FLASK_APP` | Flask application entry point | No | `app.py` |
| `FLASK_ENV` | Flask environment | No | `development` |
| `SECRET_KEY` | Secret key for session management | Yes | - |
| `DATABASE_URI` | Database connection string | No | `sqlite:///chatbot.db` |

## Customization

### Themes
You can customize the color scheme by modifying the CSS variables in `static/styles.css`:

```css
:root {
    --primary-color: #4f46e5;
    --primary-hover: #4338ca;
    --bg-color: #0f172a;
    --sidebar-bg: #1e293b;
    --text-color: #f1f5f9;
    --text-muted: #94a3b8;
    --border-color: #334155;
    --message-bg-user: #1e40af;
    --message-bg-bot: #1e293b;
    --input-bg: #1e293b;
}
```

### System Prompt
To modify the bot's personality or behavior, update the system prompt in `app.py`:

```python
system_prompt = """You are a friendly and empathetic AI assistant. 
Keep responses natural and engaging. 
Here's some context about the user: {get_user_context(user)}
Current conversation: {conversation.title or 'New Chat'}"""
```

## Troubleshooting

### Database Issues
If you encounter database-related issues, you can reset the database by:

1. Delete the `chatbot.db` file
2. Recreate the database:
   ```bash
   flask shell
   >>> from app import db
   >>> db.create_all()
   >>> exit()
   ```

### API Key Issues
Make sure you have a valid Google Gemini API key set in your `.env` file.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Google Gemini API](https://ai.google.dev/)
- [Flask](https://flask.palletsprojects.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Tailwind CSS](https://tailwindcss.com/) (inspiration for utility classes)

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request
