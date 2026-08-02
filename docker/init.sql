-- PostgreSQL initialization script
-- Creates necessary extensions for the Steam Recommender database

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fast LIKE/ILIKE text search
