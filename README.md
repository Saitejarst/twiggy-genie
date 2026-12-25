# Twiggy Genie 🍔

An AI-powered food ordering assistant built using Python, FastAPI, MCP (Model Context Protocol), and Ollama.

Twiggy Genie helps users discover restaurants, explore menus, manage carts, preview orders, place orders, and track deliveries through natural-language conversations.

## Project Architecture

The project contains three main components:

1. **Twiggy Commerce API** – Handles authentication, restaurants, menus, carts, and orders.
2. **Twiggy MCP Server** – Exposes commerce functionality through MCP tools.
3. **Genie AI Agent** – Uses a local LLM to understand user requests and interact with MCP tools.

## Technology Stack

- Python
- FastAPI
- SQLite
- SQLAlchemy
- Model Context Protocol (MCP)
- Ollama
- Llama 3.2 (3B)
- Requests

## Dataset

- 120 restaurants
- 3,000 dishes
- 40 sample user intents
- 6 cities: Bengaluru, Mumbai, Delhi, Hyderabad, Pune, Chennai

## Implemented Features

### Authentication
- User registration and login.
- Bearer token authentication.
- User-specific diet, allergen, city, and budget preferences.

### Commerce API
- Restaurant and menu search.
- Cart management.
- Order preview and confirmation.
- Order placement and tracking.
- Order cancellation.
- Order lifecycle simulation.

### MCP Server
Implemented 8 MCP tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

### AI Agent
- Natural-language food requests.
- Multi-turn conversation.
- Restaurant and dish recommendations.
- Cart preview before ordering.
- User confirmation before order placement.

### Safety Guardrails
- Vegetarian, Jain, eggetarian, and non-vegetarian diet validation.
- Allergen checks.
- Additional confirmation for orders above ₹2,000.
- Checkout revalidation.
- Restaurant prompt-injection data isolation.

## Evaluation Results

The automated evaluator tested 40 sample user intents.

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Passed | 39 |
| Failed | 0 |
| Limited by catalogue | 1 |
| Errors | 0 |
| Reported success rate | 97.5% |
| Constraint violations | 0 |
| Total MCP tool calls | 792 |
| Average tool calls | 19.8 |
| Average latency | 1.071 seconds |
| Model API cost | $0 |

**Evaluation note:** Intent 34 was classified as `LIMITED_CATALOGUE` because no matching vegetarian, allergen-safe dish under ₹150 was available in the Hyderabad dataset.

Some conversational requirements, including clarification and high-value confirmation, are marked `NOT_TESTED` by the automated MCP evaluator.

Detailed results are available in `evals/evaluation_results.json`.

## How to Run

### 1. Clone the repository

```bash
git clone https://github.com/Saitejarst/twiggy-genie.git
cd twiggy-genie
```

### 2. Create and activate virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Start Ollama

Make sure Ollama is installed and the model is available:

```bash
ollama pull llama3.2:3b
```

### 5. Start the Commerce API

```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

### 6. Start the MCP Server

In another terminal:

```powershell
python mcp_server/server.py
```

MCP endpoint:

`http://127.0.0.1:8001/mcp`

### 7. Run the Genie Agent

```powershell
python -m agent.agent
```

### 8. Run evaluations

```powershell
python evals/run_evals.py
```

## Project Status

Backend commerce functionality, MCP tools, AI agent workflows, safety guardrails, and automated evaluation have been implemented.

The Genie web application and remaining project integration work are ongoing.

## Author

**Sai Teja**

GitHub: https://github.com/Saitejarst