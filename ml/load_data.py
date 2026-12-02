"""Step 1: import the Kaggle Telco Customer Churn CSV into PostgreSQL (one time)."""
import pandas as pd
from psycopg2.extras import execute_values

from db import get_connection

CSV_PATH = "data/telco.csv"

COLUMNS = {
    "customerID": "customer_id",
    "gender": "gender",
    "SeniorCitizen": "senior_citizen",
    "Partner": "partner",
    "Dependents": "dependents",
    "tenure": "tenure",
    "PhoneService": "phone_service",
    "MultipleLines": "multiple_lines",
    "InternetService": "internet_service",
    "OnlineSecurity": "online_security",
    "OnlineBackup": "online_backup",
    "DeviceProtection": "device_protection",
    "TechSupport": "tech_support",
    "StreamingTV": "streaming_tv",
    "StreamingMovies": "streaming_movies",
    "Contract": "contract",
    "PaperlessBilling": "paperless_billing",
    "PaymentMethod": "payment_method",
    "MonthlyCharges": "monthly_charges",
    "TotalCharges": "total_charges",
    "Churn": "churn",
}

CREATE_TABLE = """
DROP TABLE IF EXISTS telco_customers;
CREATE TABLE telco_customers (
    customer_id       VARCHAR(20) PRIMARY KEY,
    gender            VARCHAR(10),
    senior_citizen    INT,
    partner           VARCHAR(3),
    dependents        VARCHAR(3),
    tenure            INT,
    phone_service     VARCHAR(3),
    multiple_lines    VARCHAR(30),
    internet_service  VARCHAR(30),
    online_security   VARCHAR(30),
    online_backup     VARCHAR(30),
    device_protection VARCHAR(30),
    tech_support      VARCHAR(30),
    streaming_tv      VARCHAR(30),
    streaming_movies  VARCHAR(30),
    contract          VARCHAR(30),
    paperless_billing VARCHAR(3),
    payment_method    VARCHAR(50),
    monthly_charges   NUMERIC(8,2),
    total_charges     NUMERIC(10,2),
    churn             VARCHAR(3)
);
"""


def main():
    df = pd.read_csv(CSV_PATH).rename(columns=COLUMNS)[list(COLUMNS.values())]
    # a few rows have a blank TotalCharges: store them as NULL
    df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce")
    df = df.astype(object).where(df.notna(), None)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(CREATE_TABLE)
    cols = ", ".join(df.columns)
    execute_values(
        cur,
        f"INSERT INTO telco_customers ({cols}) VALUES %s",
        df.values.tolist(),
    )
    conn.commit()
    cur.execute("SELECT COUNT(*) FROM telco_customers")
    print("Rows in telco_customers:", cur.fetchone()[0])
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
