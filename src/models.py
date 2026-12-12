from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Float, Boolean, Text, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def now(): return datetime.now(timezone.utc)

class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(120))
    email: Mapped[str]=mapped_column(String(255),unique=True,index=True)
    password_hash: Mapped[str]=mapped_column(String(240))
    role: Mapped[str]=mapped_column(String(20),default='traveler')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class Session(Base):
    __tablename__='sessions'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    token_hash: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))

class Guide(Base):
    __tablename__='guides'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),unique=True,index=True)
    bio: Mapped[str]=mapped_column(Text,default='')
    city: Mapped[str]=mapped_column(String(120))
    country: Mapped[str]=mapped_column(String(80),default='Việt Nam')
    lat: Mapped[float]=mapped_column(Float)
    lng: Mapped[float]=mapped_column(Float)
    languages: Mapped[str]=mapped_column(String(250),default='Tiếng Việt')
    rate_per_hour: Mapped[int]=mapped_column(Integer,default=200000)
    avatar_url: Mapped[str]=mapped_column(String(1000),default='')
    verified: Mapped[bool]=mapped_column(Boolean,default=False)
    available_now: Mapped[bool]=mapped_column(Boolean,default=False)
    is_demo: Mapped[bool]=mapped_column(Boolean,default=False)
    user: Mapped[User]=relationship()

class Experience(Base):
    __tablename__='experiences'
    id: Mapped[int]=mapped_column(primary_key=True)
    guide_id: Mapped[int]=mapped_column(ForeignKey('guides.id'),index=True)
    title: Mapped[str]=mapped_column(String(200))
    category: Mapped[str]=mapped_column(String(60))
    description: Mapped[str]=mapped_column(Text,default='')
    duration_hours: Mapped[int]=mapped_column(Integer,default=2)
    price_vnd: Mapped[int]=mapped_column(Integer)
    image_url: Mapped[str]=mapped_column(String(1000),default='')
    active: Mapped[bool]=mapped_column(Boolean,default=True)
    guide: Mapped[Guide]=relationship()

class Booking(Base):
    __tablename__='bookings'
    __table_args__=(CheckConstraint('end_at > start_at',name='end_after_start'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    traveler_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    guide_id: Mapped[int]=mapped_column(ForeignKey('guides.id'),index=True)
    experience_id: Mapped[int | None]=mapped_column(ForeignKey('experiences.id'),nullable=True)
    start_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    people: Mapped[int]=mapped_column(Integer,default=1)
    note: Mapped[str]=mapped_column(Text,default='')
    total_vnd: Mapped[int]=mapped_column(Integer)
    status: Mapped[str]=mapped_column(String(30),default='pending')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    traveler: Mapped[User]=relationship()
    guide: Mapped[Guide]=relationship()
    experience: Mapped[Experience | None]=relationship()

class Review(Base):
    __tablename__='reviews'
    __table_args__=(UniqueConstraint('booking_id',name='one_review_per_booking'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    booking_id: Mapped[int]=mapped_column(ForeignKey('bookings.id'))
    rating: Mapped[int]=mapped_column(Integer)
    comment: Mapped[str]=mapped_column(Text,default='')

class SocialPost(Base):
    __tablename__='social_posts'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    caption: Mapped[str]=mapped_column(Text,default='')
    location: Mapped[str]=mapped_column(String(160),default='')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,index=True)
    author: Mapped[User]=relationship()

class PostImage(Base):
    __tablename__='post_images'
    id: Mapped[int]=mapped_column(primary_key=True)
    post_id: Mapped[int]=mapped_column(ForeignKey('social_posts.id',ondelete='CASCADE'),index=True)
    url: Mapped[str]=mapped_column(String(500))

class PostLike(Base):
    __tablename__='post_likes'
    __table_args__=(UniqueConstraint('post_id','user_id',name='unique_post_like'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    post_id: Mapped[int]=mapped_column(ForeignKey('social_posts.id'),index=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)

class PostComment(Base):
    __tablename__='post_comments'
    id: Mapped[int]=mapped_column(primary_key=True)
    post_id: Mapped[int]=mapped_column(ForeignKey('social_posts.id'),index=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'))
    body: Mapped[str]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    author: Mapped[User]=relationship()

class Follow(Base):
    __tablename__='follows'
    __table_args__=(UniqueConstraint('follower_id','following_id',name='unique_follow'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    follower_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    following_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
