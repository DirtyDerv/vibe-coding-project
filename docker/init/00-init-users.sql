-- Simple Supabase User Setup
-- Create the essential users and roles that Supabase needs

-- Create essential roles (ignore if they already exist)
DO $$ BEGIN
    CREATE ROLE supabase_auth_admin NOINHERIT BYPASSRLS CREATEDB CREATEROLE;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE supabase_storage_admin NOINHERIT BYPASSRLS CREATEDB CREATEROLE;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE supabase_realtime_admin NOINHERIT BYPASSRLS CREATEDB CREATEROLE;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE authenticator NOINHERIT;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE anon NOINHERIT;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE authenticated NOINHERIT;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE ROLE service_role NOINHERIT BYPASSRLS;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Create users with the passwords from .env (ignore if they already exist)
DO $$ BEGIN
    CREATE USER supabase_auth_admin WITH PASSWORD 'your-super-secret-jwt-token-with-at-least-32-characters-long' LOGIN IN ROLE supabase_auth_admin;
EXCEPTION WHEN duplicate_object THEN 
    ALTER ROLE supabase_auth_admin LOGIN;
END $$;

DO $$ BEGIN
    CREATE USER supabase_storage_admin WITH PASSWORD 'your-super-secret-jwt-token-with-at-least-32-characters-long' LOGIN IN ROLE supabase_storage_admin;
EXCEPTION WHEN duplicate_object THEN 
    ALTER ROLE supabase_storage_admin LOGIN;
END $$;

DO $$ BEGIN
    CREATE USER supabase_realtime_admin WITH PASSWORD 'your-super-secret-jwt-token-with-at-least-32-characters-long' LOGIN IN ROLE supabase_realtime_admin;
EXCEPTION WHEN duplicate_object THEN 
    ALTER ROLE supabase_realtime_admin LOGIN;
END $$;

DO $$ BEGIN
    CREATE USER authenticator WITH PASSWORD 'your-super-secret-and-long-postgres-password' IN ROLE authenticator;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Grant roles to authenticator (this is required for PostgREST)
GRANT anon TO authenticator;
GRANT authenticated TO authenticator;
GRANT service_role TO authenticator;

-- Create schemas
CREATE SCHEMA IF NOT EXISTS auth AUTHORIZATION supabase_auth_admin;
CREATE SCHEMA IF NOT EXISTS storage AUTHORIZATION supabase_storage_admin;
CREATE SCHEMA IF NOT EXISTS realtime AUTHORIZATION supabase_realtime_admin;

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Grant basic permissions
GRANT USAGE ON SCHEMA public TO authenticator, anon, authenticated, service_role;
GRANT CREATE ON SCHEMA public TO authenticator;
GRANT USAGE ON SCHEMA auth TO authenticator;
GRANT USAGE ON SCHEMA storage TO authenticator;  
GRANT USAGE ON SCHEMA realtime TO authenticator;