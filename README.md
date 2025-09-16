# Frontdesk AI Supervisor System

A human-in-the-loop AI system for managing customer service requests with intelligent escalation to human supervisors.

## 🎯 Project Overview

This system implements a complete AI receptionist solution that can:
- Handle customer inquiries through a chat interface
- Escalate complex questions to human supervisors
- Learn from supervisor responses to improve future answers
- Provide real-time analytics and performance metrics

## 🏗️ Architecture

### Backend (FastAPI)
- **AI Service**: Processes customer messages and determines escalation
- **Knowledge Service**: Manages the AI's knowledge base and learning
- **Groq Service**: Handles AI responses using Groq API
- **LiveKit Service**: Manages real-time communication (simulation mode)
- **Notification Service**: Handles supervisor notifications

### Frontend
- **Customer Interface**: Chat-based customer interaction
- **Supervisor Dashboard**: Request management and response interface
- **AI Dashboard**: System monitoring and analytics

### Database Models
- **HelpRequest**: Tracks customer requests and supervisor responses
- **CustomerSession**: Manages customer interaction sessions
- **KnowledgeEntry**: Stores learned knowledge from supervisor responses

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd frontdesk-ai-supervisor
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your API keys (optional - system works in simulation mode)
   ```

5. **Initialize the knowledge base**
   ```bash
   python populate_knowledge.py
   ```

6. **Start the application**
   ```bash
   python main.py
   ```

7. **Access the interfaces**
   - Customer: http://localhost:8000/customer/
   - Supervisor: http://localhost:8000/supervisor/
   - AI Dashboard: http://localhost:8000/ai/

## 🔧 Configuration

### Environment Variables (Optional)
The system works in simulation mode without API keys, but for full functionality:

```env
# Groq AI API (for AI responses)
GROQ_API_KEY=your_groq_api_key

# LiveKit (for real-time communication)
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
LIVEKIT_URL=your_livekit_url
```

### Knowledge Base
Initial salon knowledge is loaded from `knowledge/salon_knowledge.json`. The system automatically learns from supervisor responses and stores them in the database.

## 🎮 How to Use

### For Customers
1. Open the customer interface
2. Start a conversation by asking questions
3. The AI will either answer directly or escalate to a supervisor
4. Receive responses from supervisors when escalated

### For Supervisors
1. Open the supervisor dashboard
2. View pending requests in the queue
3. Click on requests to see details
4. Respond using templates or custom messages
5. Rate response quality for learning

### For System Monitoring
1. Open the AI dashboard
2. Monitor active calls and escalations
3. View performance metrics
4. Manage the knowledge base

## 🧠 AI Learning System

The system implements intelligent learning through:

1. **Confidence Scoring**: AI rates its confidence in answers
2. **Escalation Logic**: Complex questions are escalated to humans
3. **Pattern Extraction**: Questions are simplified for knowledge matching
4. **Similarity Matching**: New questions are matched against learned knowledge
5. **Continuous Learning**: Supervisor responses update the knowledge base

### Escalation Triggers
- Low confidence scores (< 0.5 for AI-generated, < 0.2 for knowledge base)
- Specific keywords (recommend, advice, help me choose, etc.)
- Complex questions requiring human judgment

## 📊 Key Features

### ✅ Implemented
- [x] AI agent with basic salon knowledge
- [x] Intelligent escalation to human supervisors
- [x] Supervisor dashboard for request management
- [x] Knowledge base learning from supervisor responses
- [x] Real-time request queue and notifications
- [x] Customer follow-up after supervisor responses
- [x] Performance analytics and metrics
- [x] Template responses for common questions
- [x] Quality rating system for continuous improvement

### 🔄 Request Lifecycle
1. **Customer asks question** → AI processes
2. **AI determines confidence** → Escalates if needed
3. **Supervisor receives notification** → Reviews request
4. **Supervisor responds** → Customer gets answer
5. **Knowledge base updates** → AI learns for future

## 🛠️ Technical Details

### API Endpoints
- `POST /api/calls/initiate` - Start customer session
- `POST /api/calls/{call_id}/message` - Send customer message
- `GET /api/supervisor/requests/pending` - Get pending requests
- `POST /api/supervisor/requests/{id}/respond` - Supervisor response

### Database Schema
- **help_requests**: Stores customer questions and supervisor responses
- **customer_sessions**: Tracks customer interaction sessions
- **knowledge_entries**: Stores learned knowledge patterns

### Technologies Used
- **Backend**: FastAPI, SQLAlchemy, Pydantic
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **AI**: Groq API for language processing
- **Database**: SQLite (easily upgradeable to PostgreSQL)
- **Real-time**: LiveKit (simulation mode available)

## 🎯 Design Decisions

### Modular Architecture
- Separated concerns into distinct services
- Clean API design with proper error handling
- Scalable database models for future growth

### Learning System
- Simple but effective pattern matching
- Confidence-based escalation logic
- Continuous improvement through supervisor feedback

### User Experience
- Intuitive supervisor dashboard
- Template responses for efficiency
- Real-time updates and notifications

## 🚀 Future Enhancements (Phase 2)

- **Live Call Transfer**: Real-time call handoff to supervisors
- **Advanced AI**: Integration with LangChain for semantic search
- **Multi-language Support**: International customer service
- **Advanced Analytics**: Machine learning insights
- **Mobile App**: Native mobile interfaces

## 📝 Testing

The system includes comprehensive testing capabilities:
- API endpoint testing
- Knowledge base learning verification
- Escalation logic validation
- End-to-end workflow testing

## 🤝 Contributing

This project was built as part of the Frontdesk Engineering Test, demonstrating:
- Clean code architecture
- Effective problem-solving
- User experience design
- System scalability considerations

## 📄 License

This project is part of a technical assessment and is not intended for commercial use.

---

**Built with ❤️ for Frontdesk Engineering Test**