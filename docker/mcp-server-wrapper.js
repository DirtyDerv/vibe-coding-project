#!/usr/bin/env node

const express = require('express');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 3002;

app.use(cors());
app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ 
    status: 'healthy', 
    service: 'supabase-postgrest-mcp-server',
    timestamp: new Date().toISOString()
  });
});

// MCP Server information endpoint
app.get('/info', (req, res) => {
  res.json({
    name: 'Supabase PostgREST MCP Server',
    version: '1.0.0',
    description: 'Local PostgREST MCP Server for Docker Supabase environment',
    endpoints: {
      health: '/health',
      info: '/info',
      config: '/config'
    },
    tools: [
      'postgrestRequest',
      'sqlToRest'
    ],
    supabase: {
      url: process.env.SUPABASE_URL || 'http://localhost:8000',
      restUrl: process.env.SUPABASE_URL ? `${process.env.SUPABASE_URL}/rest/v1` : 'http://localhost:8000/rest/v1',
      schema: 'public'
    }
  });
});

// Configuration endpoint for connecting to local Supabase
app.get('/config', (req, res) => {
  const config = {
    mcpServers: {
      'supabase-postgrest': {
        command: 'npx',
        args: [
          '-y',
          '@supabase/mcp-server-postgrest@latest',
          '--apiUrl',
          process.env.SUPABASE_URL ? `${process.env.SUPABASE_URL}/rest/v1` : 'http://localhost:8000/rest/v1',
          '--apiKey',
          process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0',
          '--schema',
          'public'
        ],
        description: 'Local PostgREST MCP Server for Supabase'
      }
    },
    environment: {
      SUPABASE_URL: process.env.SUPABASE_URL || 'http://localhost:8000',
      SUPABASE_REST_URL: process.env.SUPABASE_URL ? `${process.env.SUPABASE_URL}/rest/v1` : 'http://localhost:8000/rest/v1',
      SUPABASE_ANON_KEY: process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0',
      POSTGRES_URL: process.env.POSTGRES_URL || 'postgresql://postgres:your-super-secret-and-long-postgres-password@localhost:5432/postgres'
    }
  };
  
  res.json(config);
});

// Direct PostgREST proxy endpoint
app.all('/rest/v1/*', async (req, res) => {
  try {
    const restUrl = process.env.SUPABASE_URL ? `${process.env.SUPABASE_URL}/rest/v1` : 'http://kong:8000/rest/v1';
    const targetUrl = `${restUrl}${req.path.replace('/rest/v1', '')}`;
    
    const headers = {
      'Content-Type': 'application/json',
      'apikey': process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0',
      'Authorization': `Bearer ${process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0'}`
    };

    const fetch = await import('node-fetch').then(m => m.default);
    
    const response = await fetch(targetUrl + (req.url.includes('?') ? '&' + req.url.split('?')[1] : ''), {
      method: req.method,
      headers: headers,
      body: req.method !== 'GET' && req.method !== 'HEAD' ? JSON.stringify(req.body) : undefined
    });

    const data = await response.text();
    res.status(response.status).json(JSON.parse(data || '{}'));
  } catch (error) {
    console.error('PostgREST proxy error:', error);
    res.status(500).json({ 
      error: 'PostgREST proxy failed',
      details: error.message
    });
  }
});

// Instructions endpoint
app.get('/', (req, res) => {
  res.json({
    message: 'Supabase PostgREST MCP Server',
    instructions: {
      step1: 'Use the /config endpoint to get MCP server configuration',
      step2: 'Add the configuration to your AI tool (Cursor, Claude, etc.)',
      step3: 'The server provides direct access to your local Supabase PostgREST API',
      step4: 'Access PostgREST directly via /rest/v1/* endpoints'
    },
    quickStart: 'curl http://localhost:3002/config | jq .mcpServers'
  });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 Supabase PostgREST MCP Server running on port ${PORT}`);
  console.log(`📊 Health check: http://localhost:${PORT}/health`);
  console.log(`📋 Info: http://localhost:${PORT}/info`);
  console.log(`🔧 Config: http://localhost:${PORT}/config`);
  console.log(`🔌 PostgREST: http://localhost:${PORT}/rest/v1/`);
  
  console.log(`✅ PostgREST URL: ${process.env.SUPABASE_URL || 'http://localhost:8000'}/rest/v1`);
  console.log(`🔑 Using API key: ${(process.env.SUPABASE_ANON_KEY || 'default').substring(0, 20)}...`);
});

process.on('SIGTERM', () => {
  console.log('🛑 Shutting down PostgREST MCP Server');
  process.exit(0);
});

process.on('SIGINT', () => {
  console.log('🛑 Shutting down PostgREST MCP Server');
  process.exit(0);
});