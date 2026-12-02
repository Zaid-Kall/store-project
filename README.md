# Store Management System

A small full-stack store system: products, customers and orders, with a machine learning module that predicts customer churn.
Built for the Database Management Systems course.

## Tech stack

- **Database:** PostgreSQL 16
- **Backend:** Python, Flask, psycopg2
- **Frontend:** HTML, CSS, JavaScript (served by nginx)
- **Machine learning:** Python, pandas, scikit-learn
- **Deployment:** Docker and Docker Compose

## Architecture

```mermaid
flowchart LR
    U[User in browser] -->|opens page| F[Frontend - nginx :8080]
    F -->|fetch JSON| B[Backend - Flask :5000]
    B -->|SQL queries| D[(PostgreSQL :5432)]
    D -->|rows| B
    B -->|JSON response| F
    M[ML container - scikit-learn] -->|reads dataset| D
    M -->|writes metrics and predictions| D
```

The frontend never talks to the database directly. It sends HTTP requests to the backend, and the backend runs SQL queries on the database.
The ML container reads the dataset directly from PostgreSQL (not from a CSV file), trains the models, and writes the results back to PostgreSQL. The backend then serves those results to the frontend.

## Database tables

### Store tables

| Table | Purpose |
|---|---|
| products | name, price, stock |
| customers | name, unique email |
| orders | which customer made the order, and when |
| order_items | links orders to products with a quantity |

`order_items` connects orders and products (many-to-many relationship).

### Machine learning tables

| Table | Purpose |
|---|---|
| telco_customers | the dataset: 7043 telecom customers with 20 features and the churn label |
| model_metrics | accuracy, precision, recall, F1 and training time for each model |
| churn_predictions | predicted churn probability for each test customer, next to the actual value |

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | /products | List all products |
| POST | /products | Add a product |
| GET | /customers | List all customers |
| POST | /customers | Add a customer |
| GET | /orders | List all orders with customer and product names |
| POST | /orders | Create an order with one or more items |
| GET | /ml/metrics | Metrics of the trained models |
| GET | /ml/predictions | Top 10 customers most likely to leave |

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

## Machine learning: customer churn prediction

**Goal:** predict which customers are likely to leave the company (churn), using the Telco Customer Churn dataset (IBM sample data, from Kaggle). The file is in `ml/data/telco.csv`.

**Pipeline:**

1. `load_data.py` loads the dataset into the `telco_customers` table in PostgreSQL.
2. `train.py` reads the data directly from PostgreSQL with an SQL query.
3. Preprocessing: remove rows with missing values, convert the label to 0/1, scale numeric columns (StandardScaler), and encode categorical columns (OneHotEncoder).
4. Split: 80% training, 20% testing (stratified).
5. Two models are trained and compared: Logistic Regression and Random Forest.
6. Metrics (accuracy, precision, recall, F1) are saved to `model_metrics`, and predictions are saved to `churn_predictions`.
7. The best model (highest F1) is marked, and the results are shown on the website.

**Run it** (the database must be running):

```
docker compose run --rm --build ml python load_data.py
docker compose run --rm ml python train.py
```

Then refresh http://localhost:8080 to see the results at the bottom of the page.

**Results** (5625 training rows, 1407 test rows):

| Model | Accuracy | Precision | Recall | F1 | Training time (s) |
|---|---|---|---|---|---|
| Logistic Regression | 0.8095 | 0.6559 | 0.5963 | 0.6246 | 0.30 |
| Random Forest | 0.7910 | 0.6266 | 0.5294 | 0.5739 | 3.23 |

Logistic Regression gives the best F1 and trains about ten times faster, so it is selected as the best model.
Reading the whole dataset from PostgreSQL takes about 0.2 seconds.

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
  ml/
    data/
      telco.csv
    db.py
    load_data.py
    train.py
    Dockerfile
    requirements.txt
  docker-compose.yml
  init.sql
```