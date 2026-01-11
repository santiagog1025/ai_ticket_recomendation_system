-- PostgreSQL initialization script
-- Enables pgvector extension and creates initial database structure

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create database if not exists (handled by Docker, but included for reference)
-- CREATE DATABASE ai_ticket_intelligence;

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE ai_ticket_intelligence TO postgres;

-- Create schema for better organization (optional)
CREATE SCHEMA IF NOT EXISTS public;

-- Set search path
SET search_path TO public;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'PostgreSQL database initialized successfully';
    RAISE NOTICE 'pgvector extension enabled';
END $$;
