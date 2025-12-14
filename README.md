# Splitwise Clone - Backend API

A comprehensive expense-sharing API built with FastAPI, PostgreSQL, and SQLAlchemy.

## Features

- **JWT Authentication** - Secure registration, login, and token refresh
- **User Management** - Profile management and friend connections
- **Group Management** - Create and manage expense groups
- **Expense Tracking** - Track shared expenses with flexible splitting
- **Smart Settlements** - Calculate optimal settlements to minimize transactions

## Tech Stack

- **FastAPI** - Modern, fast web framework
- **PostgreSQL (NeonDB)** - Database
- **SQLAlchemy** - ORM
- **Pydantic** - Data validation
- **JWT (python-jose)** - Authentication
- **Bcrypt (passlib)** - Password hashing

## Project Structure

```
backend/
├── app/
│   ├── main.py          # FastAPI application
│   ├── config.py        # Settings
│   ├── database.py      # Database connection
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   ├── routes/          # API endpoints
│   ├── utils/           # Utilities
│   └── middleware/      # Auth middleware
├── requirements.txt
└── .env.example
```

## Setup

### 1. Create virtual environment

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token

### Users
- `GET /api/v1/users/me` - Get profile
- `PUT /api/v1/users/me` - Update profile
- `GET /api/v1/users/search` - Search users
- `GET /api/v1/users/friends` - Get friends
- `POST /api/v1/users/friends/{id}` - Send friend request

### Groups
- `POST /api/v1/groups` - Create group
- `GET /api/v1/groups` - List groups
- `GET /api/v1/groups/{id}` - Get group
- `PUT /api/v1/groups/{id}` - Update group
- `DELETE /api/v1/groups/{id}` - Delete group
- `POST /api/v1/groups/{id}/members` - Add members

### Expenses
- `POST /api/v1/expenses` - Create expense
- `GET /api/v1/expenses` - List expenses
- `GET /api/v1/expenses/{id}` - Get expense
- `PUT /api/v1/expenses/{id}` - Update expense
- `DELETE /api/v1/expenses/{id}` - Delete expense

### Settlements
- `GET /api/v1/settlements/balances` - Get balances
- `GET /api/v1/settlements/suggestions` - Get settlement suggestions
- `POST /api/v1/settlements` - Record settlement
- `GET /api/v1/settlements/history` - Get history

## Split Types

1. **Equal** - Split equally among all participants
2. **Exact** - Specify exact amounts for each participant
3. **Percentage** - Split by percentage
