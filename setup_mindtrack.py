import psycopg
from psycopg.errors import DuplicateDatabase
import datetime
from config import settings

# Connection strings
# Built dynamically from Pydantic settings loaded out of .env
DSN_DEFAULT = f"dbname=postgres user={settings.postgres_user} password={settings.postgres_password} host={settings.postgres_host} port={settings.postgres_port}"
DSN_MINDTRACK = f"dbname=mindtrack_db user={settings.postgres_user} password={settings.postgres_password} host={settings.postgres_host} port={settings.postgres_port}"

def create_database():
    """Connect to the default postgres database to create mindtrack_db."""
    print("Connecting to default database...")
    try:
        # autocommit=True is required to execute CREATE DATABASE
        with psycopg.connect(DSN_DEFAULT, autocommit=True) as conn:
            with conn.cursor() as cur:
                try:
                    cur.execute("CREATE DATABASE mindtrack_db;")
                    print("✅ Database 'mindtrack_db' created successfully.")
                except DuplicateDatabase:
                    print("⚠️ Database 'mindtrack_db' already exists.")
    except Exception as e:
        print(f"❌ Failed to connect or create database: {e}")
        print("Note: Update your connection string credentials if necessary.")

def setup_tables_and_data():
    """Connect to mindtrack_db, create tables, and populate them."""
    print("Connecting to 'mindtrack_db'...")
    try:
        with psycopg.connect(DSN_MINDTRACK) as conn:
            with conn.cursor() as cur:
                # 1. Create Tables
                print("Creating tables...")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS participants (
                        id SERIAL PRIMARY KEY,
                        first_name VARCHAR(50) NOT NULL,
                        last_name VARCHAR(50) NOT NULL,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        date_of_birth DATE NOT NULL,
                        enrolled_at TIMESTAMPTZ DEFAULT now(),
                        is_active BOOLEAN DEFAULT TRUE
                    );
                """)
                
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS test_scores (
                        id SERIAL PRIMARY KEY,
                        participant_id INTEGER REFERENCES participants(id) ON DELETE CASCADE,
                        test_type VARCHAR(20) NOT NULL,
                        raw_score INTEGER NOT NULL,
                        notes TEXT,
                        taken_at TIMESTAMPTZ NOT NULL
                    );
                """)
                print("✅ Tables 'participants' and 'test_scores' created successfully.")
                print(cur.fetchall())
                # 2. Insert Data into participants and return IDs
                print("Inserting sample data into participants...")
                # We use RETURNING id so we can immediately use those IDs for the test_scores foreign keys
                cur.execute("""
                    INSERT INTO participants (first_name, last_name, email, date_of_birth, enrolled_at, is_active)
                    VALUES 
                        ('Alice', 'Smith', 'alice.smith@example.com', '1990-05-15', now(), true),
                        ('Bob', 'Jones', 'bob.jones@example.com', '1985-08-22', now(), true),
                        ('Charlie', 'Brown', 'charlie.brown@example.com', '1992-12-01', now(), false)
                    ON CONFLICT (email) DO NOTHING
                    RETURNING id;
                """)
                
                inserted_participants = cur.fetchall()
                
                if inserted_participants:
                    # We get tuples back natively, e.g., [(1,), (2,), (3,)]
                    p_id_alice = inserted_participants[0][0]
                    p_id_bob = inserted_participants[1][0] if len(inserted_participants) > 1 else None
                    
                    # 3. Insert Data into test_scores
                    print("Inserting sample data into test_scores...")
                    cur.executemany("""
                        INSERT INTO test_scores (participant_id, test_type, raw_score, notes, taken_at)
                        VALUES (%s, %s, %s, %s, %s);
                    """, [
                        (p_id_alice, 'Anxiety-G7', 15, 'Patient seemed slightly nervous.', datetime.datetime(2023, 11, 1, 9, 15, tzinfo=datetime.timezone.utc)),
                        (p_id_bob, 'Sleep-Quality', 8, 'Reported waking up frequently.', datetime.datetime(2023, 11, 2, 10, 0, tzinfo=datetime.timezone.utc)),
                        (p_id_alice, 'Memory-Recall', 24, 'Excellent recall.', datetime.datetime(2023, 11, 5, 11, 30, tzinfo=datetime.timezone.utc))
                    ])
                    print("✅ Sample test scores inserted successfully.")
                else:
                    print("⚠️ No new participants inserted (likely already exist). Skipping test_scores sample data.")

            # Connection context manager automatically commits the transaction here if no exception was raised
    except Exception as e:
        print(f"❌ Error during table/data setup: {e}")

if __name__ == "__main__":
    create_database()
    setup_tables_and_data()
