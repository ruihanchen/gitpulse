from dotenv import load_dotenv
load_dotenv()
 
import pytest
from gitpulse.db import engine
 
 
@pytest.fixture(scope="session")
def db_engine():
    return engine
 
 
@pytest.fixture(scope="session")
def db_conn(db_engine):
    conn = db_engine.connect()
    yield conn
    conn.close()