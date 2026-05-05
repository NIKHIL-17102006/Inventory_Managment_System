from sqlalchemy import create_engine

def get_engine():
    engine = create_engine(
        "mysql+mysqlconnector://root:asharaniyadav72@127.0.0.1:3306/inventory_db",
        pool_pre_ping=True,
        pool_recycle=3600
    )
    return engine
