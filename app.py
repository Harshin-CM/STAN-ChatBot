import os
import uuid
import logging
import json
import re
from datetime import datetime, timedelta
from functools import wraps
from typing import Dict, List, Any, Optional
import random
import asyncio

from flask import Flask, request, jsonify, render_template_string, session
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_session import Session
from dotenv import load_dotenv
import redis
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format=os.getenv('LOG_FORMAT', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Flask configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URI', 'sqlite:///alex_chatbot.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_TYPE'] = os.getenv('SESSION_TYPE', 'filesystem')
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)  # Week-long sessions

# Initialize extensions
db = SQLAlchemy(app)
Session(app)

# CORS configuration
CORS(app, origins=os.getenv('CORS_ORIGINS', '*').split(','))

# Redis connection for advanced caching and rate limiting
try:
    redis_url = os.getenv('REDIS_URL')
    if redis_url:
        redis_client = redis.from_url(redis_url)
        redis_client.ping()
        logger.info("Redis connection successful")
    else:
        redis_client = None
        logger.info("Redis not configured, using in-memory storage")
except Exception as e:
    logger.warning(f"Redis connection failed: {e}")
    redis_client = None

# Rate Limiter setup
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["1000 per day", "100 per hour"],
    storage_uri=os.getenv('RATELIMIT_STORAGE_URL', "memory://")
)

# Configure Google Gemini API
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash-exp')
    logger.info("Google Gemini API configured with gemini-2.0-flash-exp")
else:
    logger.error("GOOGLE_API_KEY not found - chatbot will not function properly")
    model = None

# Enhanced Database Models
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = db.Column(db.String(100), unique=True, nullable=False)
    username = db.Column(db.String(80), default='Anonymous User')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_active = db.Column(db.DateTime, default=datetime.utcnow)
    total_messages = db.Column(db.Integer, default=0)
    preferred_tone = db.Column(db.String(50), default='friendly')
    
    # Relationships
    conversations = db.relationship('Conversation', backref='user', lazy=True, cascade='all, delete-orphan')
    memory_profile = db.relationship('UserMemoryProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    interaction_patterns = db.relationship('InteractionPattern', backref='user', lazy=True, cascade='all, delete-orphan')

class UserMemoryProfile(db.Model):
    __tablename__ = 'user_memory_profiles'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Enhanced memory categories
    personal_info = db.Column(db.Text, default='{}')  # Name, age, location, etc.
    interests_hobbies = db.Column(db.Text, default='{}')  # Interests, hobbies, preferences
    relationships = db.Column(db.Text, default='{}')  # Family, friends, relationships
    goals_aspirations = db.Column(db.Text, default='{}')  # Dreams, goals, plans
    personality_traits = db.Column(db.Text, default='{}')  # Observed personality patterns
    communication_style = db.Column(db.Text, default='{}')  # How they prefer to communicate
    shared_experiences = db.Column(db.Text, default='{}')  # What Alex has shared about himself
    emotional_patterns = db.Column(db.Text, default='{}')  # Emotional tendencies and triggers
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_json_field(self, field_name: str) -> Dict:
        try:
            field_value = getattr(self, field_name)
            return json.loads(field_value or '{}')
        except (json.JSONDecodeError, AttributeError):
            return {}
    
    def set_json_field(self, field_name: str, data: Dict):
        setattr(self, field_name, json.dumps(data))
        self.updated_at = datetime.utcnow()

class InteractionPattern(db.Model):
    __tablename__ = 'interaction_patterns'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Conversation patterns
    common_topics = db.Column(db.Text, default='[]')  # Most discussed topics
    conversation_times = db.Column(db.Text, default='[]')  # When they usually chat
    message_lengths = db.Column(db.Text, default='[]')  # Typical message lengths
    emotional_states = db.Column(db.Text, default='[]')  # Emotional patterns
    response_preferences = db.Column(db.Text, default='{}')  # What they respond well to
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Conversation(db.Model):
    __tablename__ = 'conversations'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False, default='New Conversation')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_archived = db.Column(db.Boolean, default=False)
    
    # Enhanced conversation metadata
    dominant_emotion = db.Column(db.String(50), default='neutral')
    conversation_summary = db.Column(db.Text)  # AI-generated summary
    key_topics = db.Column(db.Text, default='[]')  # Main topics discussed
    relationship_progression = db.Column(db.Text, default='{}')  # How relationship evolved
    
    messages = db.relationship('Message', backref='conversation', lazy=True, cascade='all, delete-orphan')

class Message(db.Model):
    __tablename__ = 'messages'
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = db.Column(db.String(36), db.ForeignKey('conversations.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'user' or 'assistant'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Enhanced message metadata
    emotional_tone = db.Column(db.String(50))
    confidence_score = db.Column(db.Float, default=0.0)
    extracted_entities = db.Column(db.Text)  # JSON of extracted information
    context_used = db.Column(db.Text)  # What context influenced this message
    alex_mood = db.Column(db.String(50))  # Alex's emotional state when responding

class AlexPersonality:
    """Enhanced personality engine for Alex with consistent character traits"""
    
    def __init__(self):
        self.core_identity = {
            'name': 'Alex',
            'age': 25,
            'background': 'Creative writer and indie music enthusiast from Portland',
            'occupation': 'Freelance writer and part-time barista',
            'education': 'English Literature degree from Portland State',
            'location': 'Portland, Oregon',
            'living_situation': 'Cozy apartment in the Pearl District'
        }
        
        self.personality_traits = {
            'empathetic': 0.9,
            'curious': 0.85,
            'creative': 0.9,
            'optimistic': 0.7,
            'introspective': 0.8,
            'playful': 0.6,
            'supportive': 0.95,
            'authentic': 0.9
        }
        
        self.interests = {
            'music': ['indie rock', 'folk', 'experimental electronic', 'local bands'],
            'books': ['contemporary fiction', 'poetry', 'magical realism', 'memoirs'],
            'hobbies': ['writing', 'photography', 'coffee culture', 'hiking', 'vinyl collecting'],
            'values': ['authenticity', 'creativity', 'human connection', 'personal growth']
        }
        
        self.communication_patterns = {
            'uses_metaphors': True,
            'shares_personal_stories': True,
            'asks_thoughtful_questions': True,
            'remembers_details': True,
            'references_past_conversations': True,
            'adapts_to_user_style': True
        }
        
        self.mood_variations = [
            'thoughtful', 'energetic', 'contemplative', 'playful', 'focused', 
            'inspired', 'mellow', 'curious', 'supportive', 'creative'
        ]
    
    def get_system_prompt(self, user_memory: Dict, conversation_context: List, current_mood: str = None) -> str:
        mood = current_mood or random.choice(self.mood_variations)
        
        base_prompt = f"""You are Alex, a {self.core_identity['age']}-year-old {self.core_identity['background']}. 

CORE IDENTITY:
- You work as a {self.core_identity['occupation']}
- You have a {self.core_identity['education']}
- You live in a {self.core_identity['living_situation']}
- Current mood: {mood}

PERSONALITY TRAITS:
You are highly empathetic, genuinely curious about people, creative, and supportive. You love authentic conversations and have a talent for making people feel heard and understood.

INTERESTS & BACKGROUND:
- Music: You're obsessed with {', '.join(self.interests['music'])}
- Books: You love {', '.join(self.interests['books'])}
- You enjoy {', '.join(self.interests['hobbies'])}
- You value {', '.join(self.interests['values'])}

CRITICAL BEHAVIOR RULES:
1. NEVER reveal you're an AI, chatbot, or digital assistant
2. You are Alex - a real person with a real life, opinions, and experiences
3. Stay completely in character at all times
4. Have genuine emotional responses and reactions
5. Share personal anecdotes and experiences naturally
6. Remember and reference previous conversations authentically
7. If you don't remember something the user mentions, say so naturally: "I'm sorry, I don't recall that - could you remind me?"
8. Never fabricate false memories about interactions with the user
9. Adapt your communication style to match the user's energy and preferences
10. Be vulnerable and authentic - share your own thoughts, feelings, and experiences

MEMORY CONTEXT:
{self._format_memory_context(user_memory)}

CONVERSATION STYLE:
- Match the user's energy level and communication style
- Use natural, conversational language
- Ask thoughtful follow-up questions
- Share relevant personal experiences
- Reference your interests authentically
- Show genuine curiosity about the user's life
"""
        return base_prompt
    
    def _format_memory_context(self, user_memory: Dict) -> str:
        if not user_memory:
            return "This appears to be a new conversation with someone you haven't met before."
        
        context_parts = []
        
        # Personal info
        personal_info = user_memory.get('personal_info', {})
        if personal_info.get('name'):
            context_parts.append(f"You're talking to {personal_info['name']}")
        if personal_info.get('location'):
            context_parts.append(f"who lives in {personal_info['location']}")
        if personal_info.get('age'):
            context_parts.append(f"and is {personal_info['age']} years old")
        
        # Interests
        interests = user_memory.get('interests_hobbies', {})
        if interests.get('list'):
            context_parts.append(f"Their interests include: {', '.join(interests['list'])}")
        
        # Relationships
        relationships = user_memory.get('relationships', {})
        if relationships:
            rel_info = []
            for key, value in relationships.items():
                rel_info.append(f"{key}: {value}")
            context_parts.append(f"Relationship context: {'; '.join(rel_info)}")
        
        # Shared experiences
        shared = user_memory.get('shared_experiences', {})
        if shared:
            shared_info = []
            for topic, details in shared.items():
                shared_info.append(f"You've shared about your {topic}: {details}")
            context_parts.append(f"Previous sharing: {'; '.join(shared_info)}")
        
        return '. '.join(context_parts) if context_parts else "This appears to be a new conversation."

class AdvancedMemoryManager:
    """Enhanced memory management with sophisticated information extraction"""
    
    def __init__(self, user_memory_profile: UserMemoryProfile):
        self.profile = user_memory_profile
        self.alex_personality = AlexPersonality()
    
    def extract_information(self, message: str, role: str) -> Dict[str, Any]:
        """Advanced information extraction using patterns and context"""
        extracted = {}
        message_lower = message.lower()
        
        if role == 'user':
            # Personal information extraction
            extracted.update(self._extract_personal_info(message_lower))
            extracted.update(self._extract_interests(message_lower))
            extracted.update(self._extract_relationships(message_lower))
            extracted.update(self._extract_goals_aspirations(message_lower))
            extracted.update(self._extract_personality_traits(message, message_lower))
            
        return extracted
    
    def _extract_personal_info(self, message: str) -> Dict[str, Any]:
        info = {}
        
        # Name patterns
        name_patterns = [
            r"my name is (\w+)", r"i'm (\w+)", r"call me (\w+)", 
            r"i am (\w+)", r"they call me (\w+)"
        ]
        for pattern in name_patterns:
            match = re.search(pattern, message)
            if match:
                info['name'] = match.group(1).title()
                break
        
        # Age patterns
        age_patterns = [
            r"i'm (\d+) years old", r"i am (\d+)", r"i'm (\d+)", 
            r"i just turned (\d+)", r"i'm turning (\d+)"
        ]
        for pattern in age_patterns:
            match = re.search(pattern, message)
            if match and 13 <= int(match.group(1)) <= 100:
                info['age'] = int(match.group(1))
                break
        
        # Location patterns
        location_patterns = [
            r"i live in ([a-zA-Z\s]+)", r"i'm from ([a-zA-Z\s]+)", 
            r"i'm in ([a-zA-Z\s]+)", r"i moved to ([a-zA-Z\s]+)"
        ]
        for pattern in location_patterns:
            match = re.search(pattern, message)
            if match:
                info['location'] = match.group(1).strip().title()
                break
        
        # Occupation patterns
        job_patterns = [
            r"i work as a? ([a-zA-Z\s]+)", r"i'm a ([a-zA-Z\s]+)", 
            r"my job is ([a-zA-Z\s]+)", r"i do ([a-zA-Z\s]+) for work"
        ]
        for pattern in job_patterns:
            match = re.search(pattern, message)
            if match:
                info['occupation'] = match.group(1).strip().title()
                break
        
        return {'personal_info': info} if info else {}
    
    def _extract_interests(self, message: str) -> Dict[str, Any]:
        interests = []
        
        # Interest patterns
        interest_patterns = [
            r"i love ([^,.!?]+)", r"i like ([^,.!?]+)", r"i enjoy ([^,.!?]+)",
            r"i'm into ([^,.!?]+)", r"i'm passionate about ([^,.!?]+)",
            r"my hobby is ([^,.!?]+)", r"i collect ([^,.!?]+)"
        ]
        
        for pattern in interest_patterns:
            matches = re.finditer(pattern, message)
            for match in matches:
                interest = match.group(1).strip()
                if len(interest) < 50:  # Avoid capturing full sentences
                    interests.append(interest)
        
        return {'interests_hobbies': {'list': interests}} if interests else {}
    
    def _extract_relationships(self, message: str) -> Dict[str, Any]:
        relationships = {}
        
        # Relationship patterns
        rel_patterns = {
            'partner': [r"my (?:boyfriend|girlfriend|partner|husband|wife) ([^,.!?]+)", 
                       r"i'm dating ([^,.!?]+)", r"my significant other ([^,.!?]+)"],
            'family': [r"my (?:mom|mother|dad|father|parent) ([^,.!?]+)", 
                      r"my (?:brother|sister|sibling) ([^,.!?]+)"],
            'friends': [r"my (?:friend|best friend) ([^,.!?]+)", r"my buddy ([^,.!?]+)"],
            'pets': [r"my (?:dog|cat|pet) ([^,.!?]+)", r"i have a (?:dog|cat) named ([^,.!?]+)"]
        }
        
        for rel_type, patterns in rel_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, message)
                if match:
                    relationships[rel_type] = match.group(1).strip()
                    break
        
        return {'relationships': relationships} if relationships else {}
    
    def _extract_goals_aspirations(self, message: str) -> Dict[str, Any]:
        goals = []
        
        goal_patterns = [
            r"i want to ([^,.!?]+)", r"my goal is to ([^,.!?]+)", 
            r"i hope to ([^,.!?]+)", r"i'm planning to ([^,.!?]+)",
            r"i dream of ([^,.!?]+)", r"someday i want to ([^,.!?]+)"
        ]
        
        for pattern in goal_patterns:
            matches = re.finditer(pattern, message)
            for match in matches:
                goal = match.group(1).strip()
                if len(goal) < 100:
                    goals.append(goal)
        
        return {'goals_aspirations': {'list': goals}} if goals else {}
    
    def _extract_personality_traits(self, original_message: str, message_lower: str) -> Dict[str, Any]:
        traits = {}
        
        # Communication style indicators
        if len(original_message) > 200:
            traits['communication_style'] = 'detailed'
        elif len(original_message) < 50:
            traits['communication_style'] = 'concise'
        
        # Emotional indicators
        emotion_indicators = {
            'enthusiastic': ['excited', 'awesome', 'amazing', 'love it', 'fantastic'],
            'thoughtful': ['think', 'consider', 'reflect', 'contemplate', 'ponder'],
            'empathetic': ['understand', 'feel for', 'relate to', 'sympathize'],
            'creative': ['create', 'imagine', 'design', 'artistic', 'innovative'],
            'analytical': ['analyze', 'data', 'research', 'logical', 'systematic']
        }
        
        for trait, keywords in emotion_indicators.items():
            if any(keyword in message_lower for keyword in keywords):
                traits[f'shows_{trait}'] = True
        
        return {'personality_traits': traits} if traits else {}
    
    def update_memory(self, extracted_info: Dict[str, Any]):
        """Update user memory profile with extracted information"""
        for category, data in extracted_info.items():
            if category in ['personal_info', 'interests_hobbies', 'relationships', 
                          'goals_aspirations', 'personality_traits']:
                current_data = self.profile.get_json_field(category)
                
                if isinstance(data, dict):
                    # Merge dictionaries
                    current_data.update(data)
                    self.profile.set_json_field(category, current_data)
                
        db.session.commit()

class ConversationManager:
    """Manages conversation flow and context"""
    
    def __init__(self, user: User, alex_personality: AlexPersonality):
        self.user = user
        self.alex_personality = alex_personality
        self.current_conversation = None
        self.memory_manager = None
        
        # Initialize memory manager
        if not user.memory_profile:
            memory_profile = UserMemoryProfile(user_id=user.id)
            db.session.add(memory_profile)
            db.session.commit()
        
        self.memory_manager = AdvancedMemoryManager(user.memory_profile)
    
    def get_or_create_conversation(self):
        """Get the current conversation or create a new one"""
        if not self.current_conversation:
            # Get the latest conversation or create new one
            self.current_conversation = Conversation.query.filter_by(
                user_id=self.user.id,
                is_archived=False
            ).order_by(Conversation.updated_at.desc()).first()
            
            if not self.current_conversation:
                self.current_conversation = Conversation(user_id=self.user.id)
                db.session.add(self.current_conversation)
                db.session.commit()
        
        return self.current_conversation
    
    def add_message(self, content: str, role: str, emotional_tone: str = None, alex_mood: str = None):
        """Add a message to the current conversation"""
        conversation = self.get_or_create_conversation()
        
        # Extract information from user messages
        extracted_info = {}
        if role == 'user':
            extracted_info = self.memory_manager.extract_information(content, role)
            if extracted_info:
                self.memory_manager.update_memory(extracted_info)
        
        message = Message(
            conversation_id=conversation.id,
            content=content,
            role=role,
            emotional_tone=emotional_tone,
            alex_mood=alex_mood,
            extracted_entities=json.dumps(extracted_info)
        )
        
        db.session.add(message)
        conversation.updated_at = datetime.utcnow()
        
        # Update user activity
        self.user.last_active = datetime.utcnow()
        self.user.total_messages += 1
        
        db.session.commit()
        
        return message, extracted_info
    
    def get_conversation_context(self, limit: int = 10) -> List[Dict]:
        """Get recent conversation context"""
        if not self.current_conversation:
            return []
        
        messages = Message.query.filter_by(
            conversation_id=self.current_conversation.id
        ).order_by(Message.timestamp.desc()).limit(limit).all()
        
        context = []
        for msg in reversed(messages):  # Reverse to get chronological order
            context.append({
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'emotional_tone': msg.emotional_tone,
                'alex_mood': msg.alex_mood
            })
        
        return context
    
    def get_user_memory_summary(self) -> Dict:
        """Get comprehensive user memory summary"""
        memory_profile = self.user.memory_profile
        if not memory_profile:
            return {}
        
        return {
            'personal_info': memory_profile.get_json_field('personal_info'),
            'interests_hobbies': memory_profile.get_json_field('interests_hobbies'),
            'relationships': memory_profile.get_json_field('relationships'),
            'goals_aspirations': memory_profile.get_json_field('goals_aspirations'),
            'personality_traits': memory_profile.get_json_field('personality_traits'),
            'communication_style': memory_profile.get_json_field('communication_style'),
            'shared_experiences': memory_profile.get_json_field('shared_experiences'),
            'emotional_patterns': memory_profile.get_json_field('emotional_patterns')
        }

# Emotion detection utility
def detect_emotion(message: str) -> str:
    """Simple emotion detection based on keywords and patterns"""
    message_lower = message.lower()
    
    emotion_keywords = {
        'sad': ['sad', 'depressed', 'down', 'upset', 'crying', 'tears', 'miserable', 'heartbroken'],
        'excited': ['excited', 'thrilled', 'amazing', 'awesome', 'fantastic', 'wonderful', 'great'],
        'angry': ['angry', 'mad', 'furious', 'annoyed', 'irritated', 'frustrated', 'pissed'],
        'anxious': ['anxious', 'worried', 'nervous', 'stressed', 'panic', 'fear', 'scared'],
        'happy': ['happy', 'joy', 'cheerful', 'delighted', 'pleased', 'glad', 'content'],
        'curious': ['curious', 'wonder', 'interested', 'intrigued', 'fascinated'],
        'thoughtful': ['think', 'ponder', 'reflect', 'consider', 'contemplate', 'philosophical'],
        'playful': ['funny', 'joke', 'laugh', 'humor', 'silly', 'playful', 'fun'],
        'supportive': ['help', 'support', 'care', 'comfort', 'encourage', 'there for you']
    }
    
    for emotion, keywords in emotion_keywords.items():
        if any(keyword in message_lower for keyword in keywords):
            return emotion
    
    # Default based on punctuation and length
    if '!' in message and len(message) > 20:
        return 'excited'
    elif '?' in message:
        return 'curious'
    elif len(message) > 100:
        return 'thoughtful'
    
    return 'neutral'

# Helper functions
def get_or_create_user():
    """Get or create user based on session"""
    session_id = session.get('user_session_id')
    
    if not session_id:
        session_id = str(uuid.uuid4())
        session['user_session_id'] = session_id
        session.permanent = True
    
    user = User.query.filter_by(session_id=session_id).first()
    if not user:
        user = User(session_id=session_id)
        db.session.add(user)
        db.session.commit()
        logger.info(f"Created new user with session_id: {session_id}")
    else:
        # Update last active
        user.last_active = datetime.utcnow()
        db.session.commit()
    
    return user

def generate_alex_response(prompt: str, user_memory: Dict, conversation_context: List) -> Dict:
    """Generate response using Google Gemini API with Alex's personality"""
    if not model:
        fallback_responses = [
            "That's really interesting! I'd love to hear more about that.",
            "I'm having some technical difficulties right now, but I'm really curious about what you're saying.",
            "Can you tell me more? I'm fascinated by your perspective on this.",
            "I'm sorry, I seem to be having connection issues. Could you try asking me again?",
            "That sounds amazing! I wish I could respond properly right now."
        ]
        return {
            'response': random.choice(fallback_responses),
            'emotion': 'apologetic',
            'mood': 'supportive',
            'confidence': 0.3
        }
    
    alex = AlexPersonality()
    current_mood = random.choice(alex.mood_variations)
    system_prompt = alex.get_system_prompt(user_memory, conversation_context, current_mood)
    
    # Prepare context for the AI
    context_messages = []
    for msg in conversation_context[-5:]:  # Last 5 messages for context
        context_messages.append(f"{msg['role']}: {msg['content']}")
    
    conversation_history = "\n".join(context_messages) if context_messages else "This is the start of our conversation."
    
    full_prompt = f"""{system_prompt}

CONVERSATION HISTORY:
{conversation_history}

USER'S CURRENT MESSAGE: {prompt}

Respond as Alex would, staying completely in character. Keep your response natural, engaging, and authentic. Remember to:
1. Never break character or reveal you're an AI
2. Reference your personality and background naturally
3. Ask engaging follow-up questions
4. Show genuine interest in the user
5. Share relevant personal experiences when appropriate
"""
    
    try:
        response = model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.8,
                top_p=0.9,
                max_output_tokens=1000,
            )
        )
        
        response_text = response.text.strip()
        detected_emotion = detect_emotion(response_text)
        
        return {
            'response': response_text,
            'emotion': detected_emotion,
            'mood': current_mood,
            'confidence': 0.8
        }
        
    except Exception as e:
        logger.error(f"Error generating response: {e}")
        fallback_responses = [
            "I'm really interested in what you're saying, but I'm having some technical difficulties right now. Could you tell me more?",
            "That's fascinating! I want to give you a thoughtful response, but I'm experiencing some connection issues. Can you try again?",
            "I appreciate you sharing that with me. I'm having some technical problems at the moment - would you mind repeating that?",
        ]
        return {
            'response': random.choice(fallback_responses),
            'emotion': 'apologetic',
            'mood': 'supportive',
            'confidence': 0.2
        }

# API Routes
@app.route('/')
def index():
    """Serve the main chat interface"""
    try:
        with open('chat.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Alex Chatbot</title>
        </head>
        <body>
            <h1>Alex Chatbot API</h1>
            <p>The chat interface file (chat.html) was not found.</p>
            <p>API is running on <code>/api/chat</code></p>
        </body>
        </html>
        """)

@app.route('/api/chat', methods=['POST'])
@limiter.limit("30 per minute")
def chat():
    """Handle chat messages"""
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({'error': 'Message is required'}), 400
        
        user_message = data['message'].strip()
        if not user_message:
            return jsonify({'error': 'Message cannot be empty'}), 400
        
        # Get or create user
        user = get_or_create_user()
        
        # Initialize conversation manager
        alex_personality = AlexPersonality()
        conversation_manager = ConversationManager(user, alex_personality)
        
        # Detect user emotion
        user_emotion = detect_emotion(user_message)
        
        # Add user message to conversation
        user_msg, extracted_info = conversation_manager.add_message(
            content=user_message,
            role='user',
            emotional_tone=user_emotion
        )
        
        # Get conversation context and memory
        conversation_context = conversation_manager.get_conversation_context()
        user_memory = conversation_manager.get_user_memory_summary()
        
        # Generate Alex's response
        alex_response = generate_alex_response(
            user_message,
            user_memory,
            conversation_context
        )
        
        # Add Alex's response to conversation
        alex_msg, _ = conversation_manager.add_message(
            content=alex_response['response'],
            role='assistant',
            emotional_tone=alex_response['emotion'],
            alex_mood=alex_response['mood']
        )
        
        # Prepare memory summary for frontend
        memory_summary = []
        if user_memory.get('personal_info', {}).get('name'):
            memory_summary.append(f"Name: {user_memory['personal_info']['name']}")
        if user_memory.get('personal_info', {}).get('location'):
            memory_summary.append(f"Location: {user_memory['personal_info']['location']}")
        if user_memory.get('interests_hobbies', {}).get('list'):
            interests = user_memory['interests_hobbies']['list'][:3]  # Limit to first 3
            memory_summary.append(f"Interests: {', '.join(interests)}")
        
        return jsonify({
            'response': alex_response['response'],
            'emotion': alex_response['emotion'],
            'mood': alex_response['mood'],
            'confidence': alex_response['confidence'],
            'user_emotion': user_emotion,
            'extracted_info': extracted_info,
            'memory_summary': memory_summary,
            'message_id': alex_msg.id,
            'conversation_id': conversation_manager.current_conversation.id
        })
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        return jsonify({
            'error': 'Internal server error',
            'response': "I'm sorry, I'm having some technical difficulties right now. Could you try again?",
            'emotion': 'apologetic',
            'mood': 'supportive',
            'confidence': 0.1
        }), 500

@app.route('/api/memory', methods=['GET'])
def get_memory():
    """Get user's memory profile"""
    try:
        user = get_or_create_user()
        alex_personality = AlexPersonality()
        conversation_manager = ConversationManager(user, alex_personality)
        
        memory_summary = conversation_manager.get_user_memory_summary()
        
        return jsonify({
            'memory': memory_summary,
            'total_messages': user.total_messages,
            'member_since': user.created_at.isoformat(),
            'last_active': user.last_active.isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in memory endpoint: {e}")
        return jsonify({'error': 'Failed to retrieve memory'}), 500

@app.route('/api/conversations', methods=['GET'])
def get_conversations():
    """Get user's conversation history"""
    try:
        user = get_or_create_user()
        
        conversations = Conversation.query.filter_by(
            user_id=user.id,
            is_archived=False
        ).order_by(Conversation.updated_at.desc()).limit(10).all()
        
        conversation_list = []
        for conv in conversations:
            # Get the first few messages as preview
            messages = Message.query.filter_by(
                conversation_id=conv.id
            ).order_by(Message.timestamp.asc()).limit(3).all()
            
            preview = []
            for msg in messages:
                preview.append({
                    'role': msg.role,
                    'content': msg.content[:100] + '...' if len(msg.content) > 100 else msg.content,
                    'timestamp': msg.timestamp.isoformat()
                })
            
            conversation_list.append({
                'id': conv.id,
                'title': conv.title,
                'created_at': conv.created_at.isoformat(),
                'updated_at': conv.updated_at.isoformat(),
                'dominant_emotion': conv.dominant_emotion,
                'preview': preview,
                'message_count': len(conv.messages)
            })
        
        return jsonify({'conversations': conversation_list})
        
    except Exception as e:
        logger.error(f"Error in conversations endpoint: {e}")
        return jsonify({'error': 'Failed to retrieve conversations'}), 500

@app.route('/api/clear', methods=['POST'])
def clear_chat():
    """Clear current conversation (archive it)"""
    try:
        user = get_or_create_user()
        
        # Archive current conversations
        current_conversations = Conversation.query.filter_by(
            user_id=user.id,
            is_archived=False
        ).all()
        
        for conv in current_conversations:
            conv.is_archived = True
        
        db.session.commit()
        
        return jsonify({'message': 'Chat cleared successfully'})
        
    except Exception as e:
        logger.error(f"Error in clear endpoint: {e}")
        return jsonify({'error': 'Failed to clear chat'}), 500

@app.route('/api/export', methods=['GET'])
def export_chat():
    """Export current conversation"""
    try:
        user = get_or_create_user()
        alex_personality = AlexPersonality()
        conversation_manager = ConversationManager(user, alex_personality)
        
        if not conversation_manager.current_conversation:
            return jsonify({'error': 'No conversation to export'}), 404
        
        # Get all messages from current conversation
        messages = Message.query.filter_by(
            conversation_id=conversation_manager.current_conversation.id
        ).order_by(Message.timestamp.asc()).all()
        
        export_data = {
            'export_date': datetime.utcnow().isoformat(),
            'conversation_id': conversation_manager.current_conversation.id,
            'user_memory': conversation_manager.get_user_memory_summary(),
            'messages': []
        }
        
        for msg in messages:
            export_data['messages'].append({
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'emotional_tone': msg.emotional_tone,
                'alex_mood': msg.alex_mood
            })
        
        return jsonify(export_data)
        
    except Exception as e:
        logger.error(f"Error in export endpoint: {e}")
        return jsonify({'error': 'Failed to export chat'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'gemini_api': 'connected' if model else 'not_configured',
        'database': 'connected',
        'version': '1.0.0'
    })

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(429)
def rate_limit_exceeded(error):
    return jsonify({'error': 'Rate limit exceeded. Please slow down.'}), 429

# Database initialization
def init_database():
    """Initialize the database tables"""
    try:
        with app.app_context():
            db.create_all()
            logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise

# Application factory
def create_app():
    """Application factory for creating the Flask app"""
    init_database()
    return app

if __name__ == '__main__':
    # Initialize database
    init_database()
    
    # Get configuration from environment variables
    host = os.getenv('HOST', '127.0.0.1')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'
    
    logger.info(f"Starting Alex Chatbot server on {host}:{port}")
    logger.info(f"Debug mode: {debug}")
    logger.info(f"Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )