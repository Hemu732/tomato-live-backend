
# Tomato Live Backend

A REST API backend for food ordering, order dispatch, delivery partner management, and live delivery location tracking.

## Features

- Create and retrieve customer orders.
- Update order status with transition validation.
- Register and manage delivery partners.
- Assign delivery partners to orders.
- Manage delivery partner availability.
- Store GPS coordinates.
- Retrieve latest delivery locations.
- View delivery location history.
- Track orders with delivery partner details.
- Automated API testing using Pytest.

## Technology Stack

- Python 3.12
- FastAPI
- PostgreSQL 18
- SQLAlchemy
- Psycopg
- Pydantic
- Pytest
- HTTPX

## Project Structure

```text
tomato-live-backend/
├── app/
│   ├── models/
│   ├── routes/
│   ├── schemas/
│   ├── services/
│   ├── database.py
│   └── main.py
├── tests/
│   └── test_api.py
├── .env
├── .gitignore
├── create_tables.py
├── test_db.py
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd tomato-live-backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install fastapi uvicorn sqlalchemy psycopg python-dotenv pytest httpx
```

### 5. Configure PostgreSQL

Create a `.env` file in the project root:

```env
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tomato_live
```

Replace `your_password` with your PostgreSQL password.

### 6. Create database tables

```bash
python create_tables.py
```

### 7. Run the application

```bash
uvicorn app.main:app --reload
```

## API Documentation

After starting the application:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

### Orders

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/orders/` | Get all orders |
| POST | `/api/orders/` | Create an order |
| GET | `/api/orders/{order_id}` | Get order by ID |
| PATCH | `/api/orders/{order_id}/status` | Update order status |
| GET | `/api/orders/{order_id}/tracking` | Get order tracking |

### Delivery Partners

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/delivery-partners/` | Get all partners |
| POST | `/api/delivery-partners/` | Register a partner |
| PATCH | `/api/delivery-partners/{order_id}/assign/{partner_id}` | Assign partner |
| PATCH | `/api/delivery-partners/{partner_id}/availability` | Update availability |

### Delivery Locations

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/delivery-locations/` | Add GPS coordinates |
| GET | `/api/delivery-locations/{order_id}` | Get latest location |
| GET | `/api/delivery-locations/{order_id}/history` | Get location history |

### Health Checks

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API welcome message |
| GET | `/health` | Health check |

## Automated Testing

Run the automated test suite:

```bash
pytest -v
```

The test suite covers order management, status validation, partner registration, duplicate phone validation, partner assignment, and GPS tracking.

## Security

- Database credentials are stored in `.env`.
- Never upload `.env` to GitHub.
- `.gitignore` excludes sensitive environment files and the virtual environment.

## Project Status

Core backend APIs and automated tests are implemented.

**Tomato Live Backend - Version 1.0.0**
