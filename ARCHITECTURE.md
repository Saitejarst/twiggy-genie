# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering assistant built using Python, FastAPI, Streamlit, Model Context Protocol (MCP), and Ollama.

The application allows users to search for restaurants and dishes, manage shopping carts, preview orders, place orders, and track deliveries through natural-language interactions.

## 2. System Architecture Diagram

```mermaid
flowchart TD
    A[User] --> B[Streamlit Web Application]
    B --> C[Genie AI Agent]
    C --> D[Ollama - Llama 3.2 3B]
    C --> E[MCP Client]
    E --> F[Twiggy MCP Server]
    F --> G[Twiggy Commerce API]
    G --> H[(SQLite Database)]

    H --> I[Restaurants]
    H --> J[Dishes]
    H --> K[Users]
    H --> L[Cart and Orders]
```

## 3. Main Components

### A. Streamlit Frontend

Provides the user interface for:

- Registration and login.
- Food and restaurant search.
- Dietary preference management.
- Allergen warnings.
- Cart management.
- Order preview and confirmation.
- Order tracking and cancellation.

### B. Twiggy Commerce API

Built using FastAPI.

Responsibilities:

- User authentication.
- Restaurant and dish data management.
- Shopping cart operations.
- Order creation and management.
- Order tracking and cancellation.

### C. Twiggy MCP Server

The MCP server exposes commerce functionality as tools that the AI agent can call.

Implemented tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

### D. Genie AI Agent

The agent uses Ollama with Llama 3.2 (3B) to understand natural-language requests and interact with MCP tools.

Responsibilities:

- Interpret user requests.
- Extract food search constraints.
- Recommend restaurants and dishes.
- Invoke MCP tools.
- Support conversational ordering workflows.

## 4. Data Model

The application uses SQLAlchemy for database interaction.

Main entities:

| Entity | Purpose |
|---|---|
| User | Stores user accounts and preferences |
| Restaurant | Stores restaurant information |
| Dish | Stores menu items and food attributes |
| Cart | Stores active shopping cart information |
| Cart Item | Stores selected dishes and quantities |
| Order | Stores customer order information |
| Order Item | Stores dishes belonging to an order |

### Relationships

- A user can have cart items and orders.
- A restaurant can contain multiple dishes.
- A cart contains multiple cart items.
- An order contains multiple order items.
- Cart and order items reference dishes.

## 5. Data Flow

1. The user enters a food request in the Streamlit application.
2. The Genie AI Agent interprets the request.
3. The agent extracts relevant constraints such as city, diet, budget, and allergens.
4. The MCP client communicates with the Twiggy MCP server.
5. The MCP server invokes the required commerce functionality.
6. The Commerce API accesses the database.
7. Results are returned to the agent and displayed in Streamlit.
8. Users can add dishes to the cart, preview orders, confirm purchases, and track orders.

## 6. Safety and Validation

Twiggy Genie implements several safety mechanisms:

- Dietary preference validation.
- Allergen detection and warnings.
- User confirmation before placing orders.
- Additional approval for orders above ₹2,000.
- Checkout validation.
- Isolation of untrusted restaurant-provided content from system instructions.

## 7. Technology Decisions and Trade-offs

| Technology | Reason | Trade-off |
|---|---|---|
| Python | Main development language | Runtime performance compared with compiled languages |
| FastAPI | API development | Requires separate deployment and configuration |
| Streamlit | Rapid web interface development | Less frontend customization than dedicated frontend frameworks |
| SQLite | Lightweight database | Limited concurrency compared with PostgreSQL |
| MCP | Standardized AI tool integration | Requires MCP client and server communication |
| Ollama | Local LLM execution | Limited by available hardware and model capability |
| Llama 3.2 (3B) | Lightweight language model | Smaller reasoning capability than larger models |

## 8. Deployment Architecture

The project is deployed using:

- **GitHub:** Source code repository.
- **Render:** FastAPI Commerce API and MCP server hosting.
- **Streamlit Community Cloud:** Web application hosting.
- **Ollama:** Local LLM runtime for the agent development environment.

Live application:

https://twiggy-genie-hfecgyiby8at3hyh6hdsvp.streamlit.app/

GitHub repository:

https://github.com/Saitejarst/twiggy-genie

## 9. Future Improvements

- Improve multi-turn conversational handling.
- Expand restaurant and dish recommendations.
- Add real-time delivery updates.
- Improve automated testing and evaluation.
- Enhance checkout allergen acknowledgement.
- Explore scalable database infrastructure.
