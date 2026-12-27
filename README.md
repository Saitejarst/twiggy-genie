# 🍊 Twiggy Genie — AI-Powered Food Ordering Assistant

Twiggy Genie is an AI-powered food ordering assistant built using Python, FastAPI, Streamlit, Model Context Protocol (MCP), and Ollama.

It helps users discover restaurants, explore menus, find dishes based on dietary preferences, manage shopping carts, preview orders, place orders, and track deliveries through natural-language interactions.

## 🌐 Live Application

**Live Demo:** https://twiggy-genie-hfecgyiby8at3hyh6hdsvp.streamlit.app/

**GitHub Repository:** https://github.com/Saitejarst/twiggy-genie

**Backend API:** https://twiggy-genie-t909.onrender.com

**MCP Server:** https://twiggy-genie-mcp-3k72.onrender.com/mcp

## 🏗️ Project Architecture

Twiggy Genie consists of three main components:

1. **Twiggy Commerce API:** Handles user authentication, restaurant data, menus, shopping carts, and orders.
2. **Twiggy MCP Server:** Exposes commerce functionality through MCP tools.
3. **Genie AI Agent:** Uses a local LLM to understand user requests and interact with MCP tools.

### Technology Stack

- Python
- FastAPI
- Streamlit
- SQLite
- SQLAlchemy
- Model Context Protocol (MCP)
- Ollama
- Llama 3.2 (3B)
- Requests
- Git and GitHub
- Render
- Streamlit Community Cloud

## 📊 Dataset

The project uses a food ordering dataset containing:

- 120 restaurants
- 3,000 dishes
- 40 sample user intents
- 6 cities:
  - Bengaluru
  - Mumbai
  - Delhi
  - Hyderabad
  - Pune
  - Chennai

## 🚀 Implemented Features

### 1. Authentication

- User registration and login.
- Bearer token authentication.
- User-specific dietary preferences.
- Allergen, city, and budget preferences.

### 2. Restaurant and Food Discovery

- Restaurant search.
- Menu exploration.
- Dish recommendations.
- Cuisine-based search.
- Natural-language food requests.
- Dietary and budget-based filtering.

### 3. Shopping Cart and Orders

- Add dishes to cart.
- View cart contents.
- Calculate order totals.
- Preview orders before confirmation.
- Place orders.
- Track order status.
- Cancel eligible orders.

### 4. MCP Server

Implemented 8 MCP tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

### 5. AI Agent

- Natural-language understanding.
- Multi-turn conversation.
- Restaurant and dish recommendations.
- User preference-based food discovery.
- MCP tool integration.
- Cart and order workflows.

### 6. Safety Guardrails

- Vegetarian, Jain, eggetarian, and non-vegetarian diet validation.
- Allergen detection and warnings.
- Additional confirmation for orders above ₹2,000.
- Checkout validation.
- User confirmation before order placement.
- Restaurant prompt-injection data isolation.

## 📈 Evaluation Results

The automated evaluator tested 40 sample user intents.

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Passed | 39 |
| Failed | 0 |
| Limited by catalogue | 1 |
| Reported success rate | 97.5% |
| Constraint violations | 0 |
| Total MCP tool calls | 792 |
| Average tool calls | 19.8 |
| Average latency | 1.071 seconds |
| Model API cost | $0 |

### Evaluation Notes

Intent 34 was classified as `LIMITED_CATALOGUE` because no matching vegetarian, allergen-safe dish under ₹150 was available in the Hyderabad dataset.

Some conversational requirements, including clarification and high-value confirmation, were marked `NOT_TESTED` by the automated MCP evaluator.

Detailed evaluation results are available in:

`evals/evaluation_results.json`

## ⚙️ Local Setup and Installation

### Prerequisites

- Python 3.11 or later.
- Git.
- Ollama.
- Llama 3.2 (3B) model.

### 1. Clone the repository

```bash
git clone https://github.com/Saitejarst/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Do not commit your actual `.env` file or API credentials.

### 5. Install and start Ollama

Pull the model:

```bash
ollama pull llama3.2:3b
```

Make sure Ollama is running locally.

### 6. Start the Commerce API

```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

API documentation:

`http://127.0.0.1:8000/docs`

### 7. Start the MCP Server

Open another terminal:

```powershell
python -m mcp_server.server
```

Local MCP endpoint:

`http://127.0.0.1:8001/mcp`

### 8. Run the Genie Agent

```powershell
python -m agent.agent
```

### 9. Run the Streamlit Application

```powershell
python -m streamlit run frontend/app.py
```

Open the application:

`http://localhost:8501`

### 10. Run Automated Evaluations

```powershell
python evals/run_evals.py
```

## 🔐 Environment Variables

Use `.env.example` as a template for local configuration.

Never add passwords, private tokens, database credentials, or other secrets to GitHub.

The actual environment variable names should match the application's configuration.

## 🧪 Demo Login

A dedicated demo account can be used to explore the deployed application.

- Email: [Add your demo email]
- Password: [Add your demo password]

Do not publish personal account credentials.

## 📌 Project Status

| Component | Status |
|---|---|
| Commerce API | Implemented and deployed |
| MCP Server | Implemented and deployed |
| AI Agent | Implemented |
| Restaurant and dish search | Implemented |
| Authentication | Implemented |
| Cart management | Implemented |
| Order management | Implemented |
| Safety guardrails | Implemented |
| Automated evaluation | Completed |
| Streamlit frontend | Deployed |

## 🤖 AI Usage Log

AI tools were used during development to assist with:

- Python code debugging and troubleshooting.
- MCP server and tool integration.
- API development and workflow implementation.
- Natural-language food search improvements.
- Error handling and code review.
- Documentation and architecture planning.

AI-generated suggestions were reviewed, adapted, integrated, and tested during project development.

## 🔮 Future Improvements

- Improve conversational clarification and follow-up questions.
- Add more restaurants and dishes.
- Improve recommendation accuracy.
- Add real-time delivery updates.
- Enhance checkout allergen acknowledgement.
- Expand automated evaluation coverage.

## 👨‍💻 Author

**Sai Teja R**

GitHub: https://github.com/Saitejarst

**Project:** Twiggy Genie — AI-Powered Food Ordering Assistant

**Built with Python, FastAPI, MCP, Ollama and Streamlit.** 🍊
