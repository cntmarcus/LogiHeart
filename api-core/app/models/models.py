from sqlalchemy import Column, Integer, BigInteger, String, Text, Boolean, Float, Date, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False, default="Nova Viagem")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Message(Base):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    sender = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    map_data = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RouteWatch(Base):
    __tablename__ = "route_watches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    origin_name = Column(String(255), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    radius_km = Column(Integer, nullable=False, default=50)
    destination_name = Column(String(255), nullable=True)
    destination_lat = Column(Float, nullable=True)
    destination_lng = Column(Float, nullable=True)
    notify_weather = Column(Boolean, nullable=False, default=True)
    notify_accidents = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    current_status = Column(String(20), nullable=False, default="normal")
    interval_seconds = Column(Integer, nullable=False, default=300)
    next_check_at = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RoadIncident(Base):
    __tablename__ = "road_incidents"

    id = Column(Integer, primary_key=True, index=True)
    highway = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    incident_type = Column(String(30), nullable=False)
    severity = Column(String(20), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    reported_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class RouteAlert(Base):
    __tablename__ = "route_alerts"

    id = Column(Integer, primary_key=True, index=True)
    watch_id = Column(Integer, ForeignKey("route_watches.id", ondelete="CASCADE"), nullable=False)
    alert_type = Column(String(30), nullable=False)
    severity = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class NotificationChannel(Base):
    __tablename__ = "notification_channels"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)
    target = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PrfAccidentStats(Base):
    __tablename__ = "prf_accident_stats"

    id = Column(Integer, primary_key=True, index=True)
    incident_date = Column(Date, nullable=False, index=True)
    year = Column(Integer, nullable=False, index=True)
    month = Column(Integer, nullable=False, index=True)
    month_name = Column(String(20), nullable=False)
    day = Column(Integer, nullable=False)
    day_of_week = Column(String(20), nullable=False)
    uf = Column(String(2), nullable=False, index=True)
    highway = Column(String(20), nullable=False, index=True)
    accident_type = Column(String(100), nullable=False, default="Não informado")
    cause = Column(String(150), nullable=False, default="Não informada")
    total_accidents = Column(Integer, nullable=False, default=1)
    total_deaths = Column(Integer, nullable=False, default=0)
    total_injured = Column(Integer, nullable=False, default=0)
    imported_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "incident_date", "uf", "highway", "accident_type", "cause",
            name="uq_prf_stats_daily_slice"
        ),
    )
