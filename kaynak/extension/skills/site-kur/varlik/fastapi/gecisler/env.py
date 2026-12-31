from alembic import context
from sqlalchemy import create_engine

from app import modeller  # noqa: F401
from app.veritabani import Taban, motor

# İlişki denetimi kapalı ayrı bağlantı: SQLite tabloyu yeniden kurarken eski tabloyu siler.
with create_engine(motor.url).connect() as baglanti:
    context.configure(connection=baglanti, target_metadata=Taban.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
