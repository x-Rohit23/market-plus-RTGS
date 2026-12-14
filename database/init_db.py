from database.db import get_db


def init_db():

    db = get_db()

    db.executescript("""

    CREATE TABLE IF NOT EXISTS users (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    );


    CREATE TABLE IF NOT EXISTS transactions (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_id TEXT UNIQUE NOT NULL,
        transaction_type TEXT NOT NULL,
        amount REAL NOT NULL,
        sender_reference TEXT,
        receiver_reference TEXT,
        status TEXT NOT NULL,
        description TEXT,
        transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    );


    CREATE TABLE IF NOT EXISTS calculations (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        calculator_type TEXT NOT NULL,
        amount REAL NOT NULL DEFAULT 0,
        charge REAL NOT NULL DEFAULT 0,
        total REAL NOT NULL DEFAULT 0,
        result_data TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE

    );


    CREATE TABLE IF NOT EXISTS market_data (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        market_price REAL,
        change_percent REAL,
        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

    );


    CREATE TABLE IF NOT EXISTS anomaly_alerts (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_id TEXT,
        alert_type TEXT NOT NULL,
        description TEXT,
        severity TEXT DEFAULT 'MEDIUM',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(transaction_id)
        REFERENCES transactions(transaction_id)

    );

    """)

    db.commit()

    print("Database tables created successfully!")