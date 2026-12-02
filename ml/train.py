"""Step 2: read the data from PostgreSQL, train and test models, save the results back."""
import time

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC = ["senior_citizen", "tenure", "monthly_charges", "total_charges"]

QUERY = "SELECT * FROM telco_customers"


def preprocess(df):
    """Cleaning: remove incomplete rows and turn the label into 0/1."""
    df = df.copy()
    df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce")
    df["monthly_charges"] = pd.to_numeric(df["monthly_charges"], errors="coerce")
    df = df.dropna(subset=NUMERIC + ["churn"])
    ids = df["customer_id"]
    y = (df["churn"] == "Yes").astype(int)
    X = df.drop(columns=["customer_id", "churn"])
    return X, y, ids


def build_models(X):
    categorical = [c for c in X.columns if c not in NUMERIC]
    # Normalization of numbers + one-hot encoding of text columns
    prep = ColumnTransformer(
        [
            ("num", StandardScaler(), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ]
    )
    return {
        "Logistic Regression": Pipeline(
            [("prep", prep), ("model", LogisticRegression(max_iter=1000))]
        ),
        "Random Forest": Pipeline(
            [("prep", prep), ("model", RandomForestClassifier(n_estimators=200, random_state=42))]
        ),
    }


def run_experiment(df):
    """Preprocess, split 80/20, train both models, measure them. Returns the results."""
    X, y, ids = preprocess(df)
    X_train, X_test, y_train, y_test, _, ids_test = train_test_split(
        X, y, ids, test_size=0.2, random_state=42, stratify=y
    )

    results, fitted = [], {}
    for name, pipe in build_models(X).items():
        start = time.time()
        pipe.fit(X_train, y_train)
        train_seconds = time.time() - start
        pred = pipe.predict(X_test)
        results.append(
            {
                "model": name,
                "accuracy": accuracy_score(y_test, pred),
                "precision": precision_score(y_test, pred, zero_division=0),
                "recall": recall_score(y_test, pred, zero_division=0),
                "f1": f1_score(y_test, pred, zero_division=0),
                "train_seconds": train_seconds,
            }
        )
        fitted[name] = pipe

    best = max(results, key=lambda r: r["f1"])["model"]
    proba = fitted[best].predict_proba(X_test)[:, 1]
    predictions = pd.DataFrame(
        {
            "customer_id": ids_test.values,
            "churn_probability": proba.round(4),
            "predicted_churn": (proba >= 0.5).astype(int),
            "actual_churn": y_test.values,
        }
    )
    return results, best, predictions, len(X_train), len(X_test)


def save_results(conn, results, best, predictions, n_train, n_test):
    """Write the model output back to PostgreSQL."""
    from psycopg2.extras import execute_values

    cur = conn.cursor()
    cur.execute(
        """
        DROP TABLE IF EXISTS model_metrics;
        CREATE TABLE model_metrics (
            model         VARCHAR(50),
            accuracy      NUMERIC(6,4),
            precision_    NUMERIC(6,4),
            recall        NUMERIC(6,4),
            f1            NUMERIC(6,4),
            train_seconds NUMERIC(8,3),
            is_best       BOOLEAN,
            n_train       INT,
            n_test        INT,
            trained_at    TIMESTAMP DEFAULT NOW()
        );
        DROP TABLE IF EXISTS churn_predictions;
        CREATE TABLE churn_predictions (
            customer_id       VARCHAR(20) PRIMARY KEY REFERENCES telco_customers(customer_id),
            churn_probability NUMERIC(6,4),
            predicted_churn   INT,
            actual_churn      INT
        );
        """
    )
    for r in results:
        cur.execute(
            "INSERT INTO model_metrics (model, accuracy, precision_, recall, f1, train_seconds, is_best, n_train, n_test)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                r["model"], round(r["accuracy"], 4), round(r["precision"], 4),
                round(r["recall"], 4), round(r["f1"], 4), round(r["train_seconds"], 3),
                r["model"] == best, n_train, n_test,
            ),
        )
    execute_values(
        cur,
        "INSERT INTO churn_predictions (customer_id, churn_probability, predicted_churn, actual_churn) VALUES %s",
        [
            (str(a), float(b), int(c), int(d))
            for a, b, c, d in predictions.itertuples(index=False, name=None)
        ],
    )
    conn.commit()
    cur.close()


def main():
    from db import get_connection

    conn = get_connection()

    start = time.time()
    df = pd.read_sql_query(QUERY, conn)  # the data comes straight from the database
    query_seconds = time.time() - start
    print(f"Read {len(df)} rows from PostgreSQL in {query_seconds:.3f} s")

    results, best, predictions, n_train, n_test = run_experiment(df)

    print(f"\nTrain rows: {n_train}, test rows: {n_test}\n")
    print(f"{'Model':22}{'Accuracy':>10}{'Precision':>11}{'Recall':>9}{'F1':>8}{'Train s':>9}")
    for r in results:
        print(
            f"{r['model']:22}{r['accuracy']:>10.4f}{r['precision']:>11.4f}"
            f"{r['recall']:>9.4f}{r['f1']:>8.4f}{r['train_seconds']:>9.2f}"
        )
    print(f"\nBest model (highest F1): {best}")

    save_results(conn, results, best, predictions, n_train, n_test)
    print(f"Saved {len(predictions)} predictions and {len(results)} metric rows to PostgreSQL")
    conn.close()


if __name__ == "__main__":
    main()
