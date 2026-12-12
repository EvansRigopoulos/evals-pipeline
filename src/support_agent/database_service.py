
from psycopg_pool import ConnectionPool
from pgvector.psycopg import register_vector

class DBService:
    def __init__(self, dsn: str, min_size: int = 1, max_size:int = 10):
        self.dsn = dsn
        self.pool = ConnectionPool(dsn, min_size=min_size, max_size=max_size, open=False, configure=register_vector)
        
    def connect(self)-> None:
         self.pool.open(wait=True, timeout=10)
        
    def ping(self)-> bool:
        with self.pool.connection() as conn:
            return  conn.execute("SELECT 1").fetchone() == (1,)
       
    def close(self)->None:
        self.pool.close()
    
    def __enter__(self) -> "DBService":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
    