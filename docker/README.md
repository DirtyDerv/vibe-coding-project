# Supabase Docker Setup for Multi-Profile Workspace

This directory contains Docker configuration for running Supabase locally with all the components needed for RAG functionality and workflow tracking.

## Components Included

- **PostgreSQL**: Main database with vector extension (pgvector)
- **Supabase Studio**: Web interface for database management
- **PostgREST**: Automatic REST API for your database
- **Supabase Auth**: Authentication service
- **Supabase Realtime**: Real-time subscriptions
- **Supabase Storage**: File storage service
- **Kong**: API Gateway
- **Supabase Edge Functions**: Serverless functions

## Quick Start

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Reset database (destructive)
docker-compose down -v
```

## Access URLs

- **Supabase Studio**: http://localhost:3001
- **REST API**: http://localhost:8000/rest/v1
- **Auth**: http://localhost:8000/auth/v1
- **Storage**: http://localhost:8000/storage/v1
- **Realtime**: ws://localhost:8000/realtime/v1

## Default Credentials

- **Studio Username**: `supabase`
- **Studio Password**: `this_password_is_insecure_and_should_be_updated`
- **Database Host**: `localhost:5432`
- **Database Name**: `postgres`
- **Database User**: `postgres`
- **Database Password**: `your-super-secret-and-long-postgres-password`

## Environment Variables

Copy `.env.example` to `.env` and update the values:

```bash
cp .env.example .env
# Edit .env with your preferred settings
```

## Database Setup

After starting the services:

1. Navigate to http://localhost:3000
2. Login with the Studio credentials
3. Run the schema setup: `psql -h localhost -U postgres -d postgres -f ../database/supabase_schema.sql`
4. Or use the SQL editor in Studio to run the schema

## Integration with Workspace

Update your workspace `.env` file:

```bash
SUPABASE_URL=http://localhost:8000
SUPABASE_KEY=your_anon_key_here
```

The anon key can be found in the Studio dashboard or in the docker-compose.yml file.