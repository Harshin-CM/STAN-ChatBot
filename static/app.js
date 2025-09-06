document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const messageInput = document.getElementById('messageInput');
    const sendButton = document.getElementById('sendButton');
    const chatMessages = document.getElementById('chatMessages');
    const newChatBtn = document.getElementById('newChatBtn');
    const conversationList = document.getElementById('conversationList');
    const typingIndicator = document.getElementById('typingIndicator');
    const settingsBtn = document.getElementById('settingsBtn');
    const settingsModal = document.getElementById('settingsModal');
    const closeModalBtns = document.querySelectorAll('.close-modal');
    const saveSettingsBtn = document.getElementById('saveSettings');
    const userNameInput = document.getElementById('userName');
    const themeSelect = document.getElementById('themeSelect');
    const chatTitle = document.getElementById('chatTitle');

    // State
    let currentConversationId = null;
    let isProcessing = false;

    // Initialize the app
    function init() {
        loadSettings();
        loadConversations();
        setupEventListeners();
        checkForWelcomeMessage();
    }

    // Set up event listeners
    function setupEventListeners() {
        // Send message on button click or Enter key
        sendButton.addEventListener('click', handleSendMessage);
        messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSendMessage();
            }
        });

        // Auto-resize textarea
        messageInput.addEventListener('input', () => {
            messageInput.style.height = 'auto';
            messageInput.style.height = `${Math.min(messageInput.scrollHeight, 200)}px`;
        });

        // New chat button
        newChatBtn.addEventListener('click', startNewConversation);

        // Settings modal
        settingsBtn.addEventListener('click', () => {
            settingsModal.classList.add('active');
        });

        closeModalBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                settingsModal.classList.remove('active');
            });
        });

        // Save settings
        saveSettingsBtn.addEventListener('click', saveSettings);

        // Close modal when clicking outside
        settingsModal.addEventListener('click', (e) => {
            if (e.target === settingsModal) {
                settingsModal.classList.remove('active');
            }
        });
    }

    // Handle sending a message
    async function handleSendMessage() {
        const message = messageInput.value.trim();
        if (!message || isProcessing) return;

        // Add user message to chat
        addMessage('user', message);
        messageInput.value = '';
        messageInput.style.height = 'auto';
        
        // Show typing indicator
        showTypingIndicator(true);
        isProcessing = true;

        try {
            // Send message to the server
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    conversation_id: currentConversationId
                })
            });

            if (!response.ok) {
                throw new Error('Failed to send message');
            }

            const data = await response.json();
            
            // Update current conversation ID if this is a new conversation
            if (!currentConversationId) {
                currentConversationId = data.conversation_id;
                await loadConversations();
                updateActiveConversation();
            }
            
            // Add bot response to chat
            addMessage('assistant', data.response);
            
            // Update conversation list to show the latest message
            await loadConversations();
            
        } catch (error) {
            console.error('Error:', error);
            addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
        } finally {
            showTypingIndicator(false);
            isProcessing = false;
            scrollToBottom();
        }
    }

    // Add a message to the chat
    function addMessage(role, content) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message message-${role}`;
        
        // Format message content (basic markdown support)
        const formattedContent = formatMessageContent(content);
        
        // Get current time
        const now = new Date();
        const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        messageDiv.innerHTML = `
            <div class="message-content">${formattedContent}</div>
            <div class="message-time">${timeString}</div>
        `;
        
        chatMessages.appendChild(messageDiv);
        scrollToBottom();
    }

    // Format message content with basic markdown support
    function formatMessageContent(content) {
        // Simple markdown to HTML conversion
        let formatted = content
            // Bold text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            // Italic text
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            // Code blocks
            .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
            // Inline code
            .replace(/`(.*?)`/g, '<code>$1</code>')
            // Links
            .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
            // Line breaks
            .replace(/\n/g, '<br>');
            
        return formatted;
    }

    // Show/hide typing indicator
    function showTypingIndicator(show) {
        typingIndicator.style.display = show ? 'block' : 'none';
        if (show) {
            typingIndicator.classList.add('active');
        } else {
            typingIndicator.classList.remove('active');
        }
        scrollToBottom();
    }

    // Scroll chat to bottom
    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Start a new conversation
    function startNewConversation() {
        currentConversationId = null;
        chatMessages.innerHTML = '';
        chatTitle.textContent = 'New Chat';
        checkForWelcomeMessage();
        
        // Remove active class from all conversation items
        document.querySelectorAll('.conversation-item').forEach(item => {
            item.classList.remove('active');
        });
    }

    // Load conversations for the sidebar
    async function loadConversations() {
        try {
            const response = await fetch('/api/conversations');
            if (!response.ok) throw new Error('Failed to load conversations');
            
            const conversations = await response.json();
            renderConversationList(conversations);
            
            // If we have a current conversation, make sure it's active in the list
            if (currentConversationId) {
                updateActiveConversation();
            }
        } catch (error) {
            console.error('Error loading conversations:', error);
        }
    }

    // Render conversation list in the sidebar
    function renderConversationList(conversations) {
        if (conversations.length === 0) {
            conversationList.innerHTML = '<div class="empty-state">No conversations yet</div>';
            return;
        }
        
        conversationList.innerHTML = conversations.map(conv => `
            <div class="conversation-item ${conv.id === currentConversationId ? 'active' : ''}" 
                 data-id="${conv.id}">
                <span class="icon">💬</span>
                <span class="truncate">${conv.title}</span>
                <span class="message-count">${conv.message_count}</span>
            </div>
        `).join('');
        
        // Add click handlers to conversation items
        document.querySelectorAll('.conversation-item').forEach(item => {
            item.addEventListener('click', () => loadConversation(item.dataset.id));
        });
    }

    // Load a specific conversation
    async function loadConversation(conversationId) {
        try {
            const response = await fetch(`/api/conversation/${conversationId}`);
            if (!response.ok) throw new Error('Failed to load conversation');
            
            const conversation = await response.json();
            
            // Update UI
            currentConversationId = conversation.id;
            chatTitle.textContent = conversation.title || 'Untitled';
            
            // Clear and repopulate messages
            chatMessages.innerHTML = '';
            conversation.messages.forEach(msg => {
                addMessage(msg.role, msg.content);
            });
            
            // Update active state in sidebar
            updateActiveConversation();
            
        } catch (error) {
            console.error('Error loading conversation:', error);
            alert('Failed to load conversation');
        }
    }

    // Update active conversation in the sidebar
    function updateActiveConversation() {
        document.querySelectorAll('.conversation-item').forEach(item => {
            if (item.dataset.id === currentConversationId) {
                item.classList.add('active');
                // Update title in case it changed
                const title = chatTitle.textContent;
                const titleSpan = item.querySelector('.truncate');
                if (titleSpan && title) {
                    titleSpan.textContent = title;
                }
            } else {
                item.classList.remove('active');
            }
        });
    }

    // Check if we should show the welcome message
    function checkForWelcomeMessage() {
        if (chatMessages.children.length === 0) {
            chatMessages.innerHTML = `
                <div class="welcome-message">
                    <h2>Welcome to STAN Chatbot</h2>
                    <p>I'm your friendly AI assistant. How can I help you today?</p>
                </div>
            `;
        }
    }

    // Load user settings
    function loadSettings() {
        const settings = JSON.parse(localStorage.getItem('chatbotSettings') || '{}');
        
        // Apply theme
        if (settings.theme) {
            document.documentElement.setAttribute('data-theme', settings.theme);
            themeSelect.value = settings.theme;
        }
        
        // Apply user name
        if (settings.userName) {
            userNameInput.value = settings.userName;
            const userAvatar = document.querySelector('.user-avatar');
            if (userAvatar) {
                userAvatar.textContent = settings.userName.charAt(0).toUpperCase();
            }
        }
    }

    // Save user settings
    function saveSettings() {
        const settings = {
            theme: themeSelect.value,
            userName: userNameInput.value.trim()
        };
        
        // Save to localStorage
        localStorage.setItem('chatbotSettings', JSON.stringify(settings));
        
        // Apply theme
        document.documentElement.setAttribute('data-theme', settings.theme);
        
        // Update user avatar
        if (settings.userName) {
            const userAvatar = document.querySelector('.user-avatar');
            if (userAvatar) {
                userAvatar.textContent = settings.userName.charAt(0).toUpperCase();
            }
        }
        
        // Close modal
        settingsModal.classList.remove('active');
    }

    // Initialize the app
    init();
});
