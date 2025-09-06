# Contributing to STAN Chatbot

Thank you for your interest in contributing to the STAN Chatbot project!

## Getting Started

1. Fork the repository on GitHub
2. Clone your fork locally
   ```bash
   git clone https://github.com/yourusername/stan-chatbot.git
   cd stan-chatbot
   ```
3. Set up the development environment (see Development Setup)

## Development Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```

2. Install development dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. Initialize the database:
   ```bash
   flask shell
   >>> from app import db
   >>> db.create_all()
   >>> exit()
   ```

## Making Changes

1. Create a new branch for your feature/fix:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes following the code style guidelines

3. Run tests:
   ```bash
   pytest
   ```

4. Commit your changes with a descriptive message

5. Push to your fork and open a Pull Request

## Code Style

- Follow PEP 8 for Python code
- Use docstrings for all public functions/classes
- Keep lines under 100 characters
- Use type hints for better code clarity

## Testing

Run the test suite:
```bash
pytest
```

## License

By contributing, you agree that your contributions will be licensed under the project's [MIT License](LICENSE).
