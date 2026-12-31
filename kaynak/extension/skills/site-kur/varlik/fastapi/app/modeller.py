"""Veritabanı tabloları. Alan ekleyip çıkarınca veritabanı güncelleme adımı üretilmelidir."""
from datetime import date
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Taban
