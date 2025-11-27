# MemoryBot AI 🧠

A production-grade AI chatbot with sophisticated context memory capabilities, supporting both short-term (conversational) and long-term (persistent) memory.

![MemoryBot AI](./docs/screenshot.png)

## ✨ Features

- **🔄 Dual Memory System**: Short-term conversation context and long-term persistent knowledge
- **🎯 Hallucination Prevention**: Grounded responses using memory retrieval and validation
- **🔐 Secure Authentication**: JWT-based auth with token refresh
- **⚡ Real-time Chat**: Responsive chat interface with typing indicators
- **📊 Memory Visualization**: See what memories are being used in each response
- **🐳 Docker Ready**: Easy deployment with Docker Compose
- **🔌 REST API**: Full-featured API with OpenAPI documentation

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React.js)                      │
│    Chat UI  │  Auth Pages  │  Memory Panel  │  Settings     │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ REST API / WebSocket
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                   REST API Endpoints                    │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │               LangGraph Orchestration                   │ │
│  │   Input → Memory → Context → Generate → Validate       │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
           │                    │                    │
           ▼                    ▼                    ▼
    ┌───────────┐      ┌────────────────┐    ┌──────────┐
    │  OpenAI   │      │   ChromaDB     │    │  SQLite  │
    │  GPT-4    │      │ Vector Store   │    │ Database │
    └───────────┘      └────────────────┘    └──────────┘
```

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API Key

### 1. Clone and Configure

```bash
# Clone the repository
git clone https://github.com/yourusername/memorybot-ai.git
cd memorybot-ai

# Copy environment template
cp backend/.env.example backend/.env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=your-api-key-here
```

### 2. Start with Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/api/v1/docs

## 💻 Local Development

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your settings

# Run the server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## 📁 Project Structure

```
memorybot-ai/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # API endpoints
│   │   ├── agents/           # LangGraph orchestration
│   │   ├── core/             # Config, security, logging
│   │   ├── db/               # Database & vector store
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── main.py           # FastAPI app
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── services/         # API services
│   │   ├── store/            # Zustand state
│   │   └── App.jsx
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 🔑 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user

### Chat
- `POST /api/v1/chat/message` - Send message to chatbot
- `GET /api/v1/chat/sessions` - List all sessions
- `GET /api/v1/chat/sessions/{id}` - Get session with messages
- `DELETE /api/v1/chat/sessions/{id}` - Delete session

### Memory
- `GET /api/v1/memory/short-term/{session_id}` - Get session context
- `GET /api/v1/memory/long-term` - Get long-term memories
- `POST /api/v1/memory/long-term` - Add memory manually
- `GET /api/v1/memory/search` - Search memories

## 🧠 Memory System

### Short-Term Memory
- Stores recent conversation context
- Sliding window of last N messages
- Session-specific

### Long-Term Memory
- Persistent facts extracted from conversations
- User preferences and information
- Semantic search for retrieval

### Hallucination Prevention
1. **Grounding**: Responses cite memory sources
2. **Validation**: Cross-reference with stored memories
3. **Confidence Scoring**: Track response reliability
4. **Graceful Uncertainty**: Acknowledge when information is missing

## 🔧 Configuration

Key environment variables:

```env
# OpenAI
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Memory Settings
SHORT_TERM_MEMORY_SIZE=10
LONG_TERM_MEMORY_TOP_K=5
MEMORY_RELEVANCE_THRESHOLD=0.7

# Security
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# With coverage
pytest --cov=app

# Frontend tests
cd frontend
npm test
```

## 📊 Performance

- Response Time: < 2 seconds for 90% of queries
- Memory Retrieval: < 200ms
- Concurrent Users: 100+

## 🛣️ Roadmap

- [ ] Multi-modal memory (images, documents)
- [ ] Voice interface
- [ ] Memory sharing between users
- [ ] Mobile applications
- [ ] Analytics dashboard

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for GPT and embedding models
- LangChain/LangGraph for AI orchestration
- ChromaDB for vector storage
- FastAPI for the amazing web framework
