# Store Management System

A small full-stack store system: products, customers and orders.
Built for the Database Management Systems course.

## Tech stack

- **Database:** PostgreSQL 16
- **Backend:** Python, Flask, psycopg2
- **Frontend:** HTML, CSS, JavaScript (served by nginx)
- **Deployment:** Docker and Docker Compose

## Architecture

```mermaid
flowchart LR
    U[User in browser] -->|opens page| F[Frontend - nginx :8080]
    F -->|fetch JSON| B[Backend - Flask :5000]
    B -->|SQL queries| D[(PostgreSQL :5432)]
    D -->|rows| B
    B -->|JSON response| F
```

The frontend never talks to the database directly. It sends HTTP requests to the backend, and the backend runs SQL queries on the database.

## Database tables

| Table | Purpose |
|---|---|
| products | name, price, stock |
| customers | name, unique email |
| orders | which customer made the order, and when |
| order_items | links orders to products with a quantity |

`order_items` connects orders and products (many-to-many relationship).

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | /products | List all products |
| POST | /products | Add a product |
| GET | /customers | List all customers |
| POST | /customers | Add a customer |
| GET | /orders | List all orders with customer and product names |
| POST | /orders | Create an order with one or more items |

Example body for `POST /orders`:

```json
{
  "customer_id": 1,
  "items": [
    {"product_id": 1, "quantity": 2},
    {"product_id": 2, "quantity": 1}
  ]
}
```

## How to run

```
git clone https://github.com/Zaid-Kall/store-project.git
cd store-project
docker compose up -d --build
```

Then open http://localhost:8080 in the browser.

To stop everything:

```
docker compose down
```

The tables and sample products are created automatically from `init.sql` the first time the database starts.

## Project structure

```
store-project/
  backend/
    app.py
    Dockerfile
    requirements.txt
  frontend/
    index.html
    Dockerfile
  docker-compose.yml
  init.sql
```