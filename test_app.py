import os
import pytest
from app import app, db, User, Conversation, Message, UserPreference
from datetime import datetime, timedelta

# Test configuration
TEST_DATABASE_URI = 'sqlite:///test_chatbot.db'

@pytest.fixture
def client():
    """Create a test client for the app."""
    # Configure the app for testing
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = TEST_DATABASE_URI
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.test_client() as client:
        with app.app_context():
            # Create all tables
            db.create_all()
            
            # Create a test user
            test_user = User(id='test-user-123')
            db.session.add(test_user)
            
            # Create a test conversation
            test_conversation = Conversation(
                id='test-conv-123',
                user_id='test-user-123',
                title='Test Conversation',
                created_at=datetime.utcnow()
            )
            db.session.add(test_conversation)
            
            # Add some test messages
            messages = [
                Message(
                    conversation_id='test-conv-123',
                    role='user',
                    content='Hello, bot!',
                    timestamp=datetime.utcnow() - timedelta(minutes=10)
                ),
                Message(
                    conversation_id='test-conv-123',
                    role='assistant',
                    content='Hello! How can I help you today?',
                    timestamp=datetime.utcnow() - timedelta(minutes=9, seconds=50)
                )
            ]
            db.session.add_all(messages)
            
            # Add a test preference
            preference = UserPreference(
                user_id='test-user-123',
                key='theme',
                value='dark',
                updated_at=datetime.utcnow()
            )
            db.session.add(preference)
            
            db.session.commit()
            
        yield client
        
        # Clean up after tests
        with app.app_context():
            db.session.remove()
            db.drop_all()
            
            # Remove the test database file
            if os.path.exists('test_chatbot.db'):
                os.remove('test_chatbot.db')

def test_index_page(client):
    """Test that the index page loads successfully."""
    response = client.get('/')
    assert response.status_code == 200
    assert b'STAN Chatbot' in response.data

def test_chat_endpoint(client):
    """Test the chat endpoint with a valid message."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    response = client.post('/api/chat', 
                         json={'message': 'Hello, test!', 'conversation_id': 'test-conv-123'})
    
    assert response.status_code == 200
    data = response.get_json()
    assert 'response' in data
    assert 'conversation_id' in data

def test_get_conversations(client):
    """Test retrieving the list of conversations."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    response = client.get('/api/conversations')
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert data[0]['id'] == 'test-conv-123'

def test_get_single_conversation(client):
    """Test retrieving a single conversation."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    response = client.get('/api/conversation/test-conv-123')
    assert response.status_code == 200
    data = response.get_json()
    assert data['id'] == 'test-conv-123'
    assert len(data['messages']) == 2

def test_get_nonexistent_conversation(client):
    """Test retrieving a conversation that doesn't exist."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    response = client.get('/api/conversation/nonexistent-conv')
    assert response.status_code == 404

def test_get_preferences(client):
    """Test retrieving user preferences."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    response = client.get('/api/preferences')
    assert response.status_code == 200
    data = response.get_json()
    assert 'theme' in data
    assert data['theme'] == 'dark'

def test_update_preferences(client):
    """Test updating user preferences."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    # Update theme preference
    response = client.post('/api/preferences', 
                         json={'theme': 'light', 'font_size': 'medium'})
    
    assert response.status_code == 200
    data = response.get_json()
    assert data['theme'] == 'light'
    assert data['font_size'] == 'medium'
    
    # Verify the update was saved
    response = client.get('/api/preferences')
    data = response.get_json()
    assert data['theme'] == 'light'
    assert data['font_size'] == 'medium'

def test_new_conversation(client):
    """Test starting a new conversation."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    # Get initial count of conversations
    response = client.get('/api/conversations')
    initial_count = len(response.get_json())
    
    # Start a new conversation
    response = client.post('/api/chat', 
                         json={'message': 'Starting a new conversation'})
    
    assert response.status_code == 200
    data = response.get_json()
    assert 'conversation_id' in data
    assert data['conversation_id'] != 'test-conv-123'
    
    # Verify the conversation was created
    response = client.get('/api/conversations')
    data = response.get_json()
    assert len(data) == initial_count + 1

def test_invalid_chat_request(client):
    """Test sending an invalid chat request."""
    with client.session_transaction() as sess:
        sess['user_id'] = 'test-user-123'
    
    # Empty message
    response = client.post('/api/chat', json={'message': ''})
    assert response.status_code == 400
    
    # No message field
    response = client.post('/api/chat', json={})
    assert response.status_code == 400

def test_unauthorized_access(client):
    """Test accessing protected endpoints without authentication."""
    # No user session
    endpoints = [
        ('GET', '/api/conversations'),
        ('GET', '/api/conversation/test-conv-123'),
        ('POST', '/api/chat'),
        ('GET', '/api/preferences'),
        ('POST', '/api/preferences')
    ]
    
    for method, endpoint in endpoints:
        if method == 'GET':
            response = client.get(endpoint)
        else:
            response = client.post(endpoint, json={})
        
        # Should redirect to login or return 401/403
        assert response.status_code in (302, 401, 403)

if __name__ == '__main__':
    pytest.main()
