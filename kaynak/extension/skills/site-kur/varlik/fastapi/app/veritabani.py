"""Veritabanı bağlantısı. Dosya VERI_KLASORU içindedir; yapı değişiklikleri gecisler/ klasöründeki adımlarla uygulanır."""
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import datetime

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

from app import ayarlar

DOSYA = ayarlar.VERI_KLASORU / "site.db"
motor = create_engine(f"sqlite:///{DOSYA.as_posix()}")
_HARF = str.maketrans("çğıöşüâîûİ", "cgiosuaiui")


def sade(s: str | None) -> str | None:
    """Aramada büyük küçük harf ve Türkçe harf farkını kaldırır."""
    return s if s is None else s.replace("İ", "i").lower().translate(_HARF)


@event.listens_for(motor, "connect")
def _baglanti_acildi(baglanti, _):
    baglanti.execute("PRAGMA foreign_keys=ON")
    baglanti.create_function("sade", 1, sade, deterministic=True)


class Taban(DeclarativeBase):
    metadata = MetaData(naming_convention={"ix": "ix_%(column_0_label)s", "uq": "uq_%(table_name)s_%(column_0_name)s",
                                           "fk": "fk_%(table_name)s_%(column_0_name)s", "pk": "pk_%(table_name)s"})


def oturum() -> Iterator[Session]:
    with Session(motor) as o:
        yield o


def guncelle() -> None:
    """Veritabanını son yapıya getirir; dolu veritabanının önce yedeğini alır. Site her açılışta çağırır."""
    ayar = Config()
    ayar.set_main_option("script_location", (ayarlar.KOK / "gecisler").as_posix().replace("%", "%%"))
    with motor.connect() as b:
        simdi = MigrationContext.configure(b).get_current_revision()
    if simdi == ScriptDirectory.from_config(ayar).get_current_head():
        return
    if simdi:
        yedek = DOSYA.with_name(f"site-yedek-{datetime.now():%Y%m%d-%H%M%S}.db")
        with closing(sqlite3.connect(DOSYA)) as k, closing(sqlite3.connect(yedek)) as h:
            k.backup(h)
    command.upgrade(ayar, "head")
