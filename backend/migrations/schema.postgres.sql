BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE users (
    id VARCHAR(36) NOT NULL, 
    email VARCHAR(320) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE user_settings (
    user_id VARCHAR(36) NOT NULL, 
    default_language VARCHAR(40) NOT NULL, 
    default_tone VARCHAR(60) NOT NULL, 
    default_audience VARCHAR(300) NOT NULL, 
    default_platforms JSON NOT NULL, 
    default_youtube_formats JSON NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (user_id), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE videos (
    id VARCHAR(36) NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    storage_key VARCHAR(512) NOT NULL, 
    thumbnail_key VARCHAR(512), 
    original_filename VARCHAR(255) NOT NULL, 
    mime_type VARCHAR(100) NOT NULL, 
    size_bytes BIGINT NOT NULL, 
    duration_seconds FLOAT, 
    width INTEGER, 
    height INTEGER, 
    has_audio BOOLEAN NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    topic VARCHAR(300), 
    audience VARCHAR(300), 
    language VARCHAR(40) NOT NULL, 
    tone VARCHAR(60), 
    context TEXT, 
    platforms JSON NOT NULL, 
    youtube_formats JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_videos_created_at ON videos (created_at);

CREATE INDEX ix_videos_owner_id ON videos (owner_id);

CREATE INDEX ix_videos_status ON videos (status);

CREATE TABLE generated_content (
    id VARCHAR(36) NOT NULL, 
    video_id VARCHAR(36) NOT NULL, 
    platform VARCHAR(20) NOT NULL, 
    format VARCHAR(20) NOT NULL, 
    output JSON NOT NULL, 
    edited_output JSON, 
    version INTEGER NOT NULL, 
    provider VARCHAR(40) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE CASCADE, 
    CONSTRAINT uq_content_video_platform UNIQUE (video_id, platform, format)
);

CREATE INDEX ix_generated_content_video_id ON generated_content (video_id);

CREATE TABLE generation_jobs (
    id VARCHAR(36) NOT NULL, 
    video_id VARCHAR(36) NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    job_type VARCHAR(20) NOT NULL, 
    state VARCHAR(20) NOT NULL, 
    stage VARCHAR(40), 
    progress INTEGER NOT NULL, 
    payload JSON NOT NULL, 
    warnings JSON NOT NULL, 
    error_code VARCHAR(64), 
    error_message TEXT, 
    recoverable BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    started_at TIMESTAMP WITH TIME ZONE, 
    finished_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE CASCADE
);

CREATE INDEX ix_generation_jobs_created_at ON generation_jobs (created_at);

CREATE INDEX ix_generation_jobs_owner_id ON generation_jobs (owner_id);

CREATE INDEX ix_generation_jobs_state ON generation_jobs (state);

CREATE INDEX ix_generation_jobs_video_id ON generation_jobs (video_id);

CREATE TABLE video_analyses (
    id VARCHAR(36) NOT NULL, 
    video_id VARCHAR(36) NOT NULL, 
    transcript TEXT, 
    transcript_status VARCHAR(20) NOT NULL, 
    transcript_language VARCHAR(40), 
    visual_status VARCHAR(20) NOT NULL, 
    visual_summary TEXT, 
    visual_observations JSON NOT NULL, 
    on_screen_text JSON NOT NULL, 
    frames JSON NOT NULL, 
    media_info JSON NOT NULL, 
    content_brief JSON NOT NULL, 
    warnings JSON NOT NULL, 
    provider VARCHAR(40) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE CASCADE, 
    UNIQUE (video_id)
);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;

