from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class RSSSource(Base):
    __tablename__ = "rss_sources"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(120), nullable=False)
    url = Column(String(500), unique=True, nullable=False)
    category = Column(String(80), default="Tổng hợp")
    enabled = Column(Boolean, default=True)
    last_fetched_at = Column(DateTime, nullable=True)
    fetch_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Article(Base):
    __tablename__ = "articles"
    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(String(1000), nullable=False)
    normalized_url = Column(String(1000), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    summary = Column(Text, nullable=True)
    content = Column(Text, nullable=False)
    source_name = Column(String(120), nullable=False)
    author = Column(String(120), nullable=True)
    category = Column(String(80), default="Tổng hợp")
    published_at = Column(DateTime, nullable=True)
    thumbnail_url = Column(String(1000), nullable=True)
    content_hash = Column(String(64), index=True, nullable=False)
    news_score = Column(Float, default=0.0)
    recency_score = Column(Float, default=0.0)
    cross_source_count = Column(Integer, default=1)
    cluster_id = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    projects = relationship("Project", back_populates="article")

class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True) # UUID
    title = Column(String(500), nullable=False)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=True)
    status = Column(String(50), default="draft") # draft, script_ready, media_ready, rendering, completed, failed
    template_name = Column(String(80), default="News Modern")
    resolution = Column(String(50), default="1080x1920")
    fps = Column(Integer, default=30)
    duration = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    article = relationship("Article", back_populates="projects")
    scripts = relationship("Script", back_populates="project", cascade="all, delete-orphan")
    audio_files = relationship("AudioFile", back_populates="project", cascade="all, delete-orphan")
    video_files = relationship("VideoFile", back_populates="project", cascade="all, delete-orphan")

class Script(Base):
    __tablename__ = "scripts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    title = Column(String(500), nullable=False)
    hook = Column(Text, nullable=True)
    ending = Column(Text, nullable=True)
    narration = Column(Text, nullable=False)
    category = Column(String(80), default="Tin tức")
    duration = Column(Integer, default=60)
    hashtags_json = Column(Text, default="[]")
    sources_json = Column(Text, default="[]")
    raw_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="scripts")
    scenes = relationship("Scene", back_populates="script", cascade="all, delete-orphan")

class Scene(Base):
    __tablename__ = "scenes"
    id = Column(Integer, primary_key=True, autoincrement=True)
    script_id = Column(Integer, ForeignKey("scripts.id"), nullable=False)
    scene_order = Column(Integer, nullable=False)
    duration = Column(Float, default=5.0)
    narration = Column(Text, nullable=False)
    visual_description = Column(Text, nullable=True)
    search_keywords_json = Column(Text, default="[]")
    subtitle = Column(Text, nullable=True)
    is_locked = Column(Boolean, default=False)

    script = relationship("Script", back_populates="scenes")
    images = relationship("SceneImage", back_populates="scene", cascade="all, delete-orphan")

class SceneImage(Base):
    __tablename__ = "scene_images"
    id = Column(Integer, primary_key=True, autoincrement=True)
    scene_id = Column(Integer, ForeignKey("scenes.id"), nullable=False)
    image_url = Column(String(1000), nullable=False)
    local_path = Column(String(500), nullable=True)
    crop_path = Column(String(500), nullable=True)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    is_selected = Column(Boolean, default=False)
    license_info = Column(String(200), default="Fair Use / Web Preview")
    source_url = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    scene = relationship("Scene", back_populates="images")

class AudioFile(Base):
    __tablename__ = "audio_files"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    scene_id = Column(Integer, ForeignKey("scenes.id"), nullable=True)
    engine = Column(String(50), default="edge_tts")
    voice = Column(String(100), default="vi-VN-HoaiMyNeural")
    speed = Column(Float, default=1.0)
    pitch = Column(Float, default=1.0)
    local_path = Column(String(500), nullable=False)
    duration_seconds = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="audio_files")

class VideoFile(Base):
    __tablename__ = "video_files"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=False)
    output_path = Column(String(500), nullable=False)
    resolution = Column(String(50), default="1080x1920")
    fps = Column(Integer, default=30)
    duration_seconds = Column(Float, default=0.0)
    file_size_bytes = Column(Integer, default=0)
    render_template = Column(String(80), default="News Modern")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="video_files")

class Task(Base):
    __tablename__ = "tasks"
    id = Column(String(36), primary_key=True)
    name = Column(String(200), nullable=False)
    task_type = Column(String(50), nullable=False) # rss_fetch, script_gen, tts_gen, image_search, video_render, batch
    status = Column(String(30), default="pending") # pending, running, completed, failed, cancelled
    progress = Column(Integer, default=0)
    current_step = Column(String(200), default="")
    total_steps = Column(Integer, default=1)
    message = Column(Text, default="")
    error_details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AppSetting(Base):
    __tablename__ = "app_settings"
    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=True)
    is_encrypted = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
