def detect_anomalies(transactions):

    alerts = []

    for transaction in transactions:

        if transaction["amount"] >= 1000000:
            alerts.append({
                "transaction_id": transaction["transaction_id"],
                "alert_type": "HIGH_AMOUNT",
                "description": "Transaction amount is unusually high.",
                "severity": "HIGH"
            })

        if transaction["status"] == "FAILED":
            alerts.append({
                "transaction_id": transaction["transaction_id"],
                "alert_type": "FAILED_TRANSACTION",
                "description": "Transaction has failed.",
                "severity": "MEDIUM"
            })

    return alerts