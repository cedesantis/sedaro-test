import json
import os
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

from celery_app import celery
from simulator import Simulator
from store import QRangeStore


class Base(DeclarativeBase):
    pass


class Simulation(Base):
    __tablename__ = 'simulation'
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[str]


_engine = create_engine(
    os.environ.get('DATABASE_URL', 'sqlite:////app/instance/database.db')
)
Base.metadata.create_all(_engine)


@celery.task(bind=True)
def run_simulation(self, init: dict):
    t_start = datetime.now()
    try:
        store = QRangeStore()
        simulator = Simulator(store=store, init=init)
        simulator.simulate()

        with Session(_engine) as session:
            simulation = Simulation(data=json.dumps(store.store))
            session.add(simulation)
            session.commit()
            sim_id = simulation.id

        duration = (datetime.now() - t_start).total_seconds()
        return {'simulation_id': sim_id, 'duration': duration}
    except Exception as exc:
        self.update_state(state='FAILURE', meta={'error': str(exc)})
        raise
