import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

serve(async (req) => {
  // Handle CORS preflight requests
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    // Create Supabase client
    const supabaseClient = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_ANON_KEY') ?? '',
      {
        global: {
          headers: { Authorization: req.headers.get('Authorization')! },
        },
      }
    )

    // Example function: Generate embeddings using Google Gemini
    const { text, provider = 'gemini' } = await req.json()
    
    if (!text) {
      return new Response(
        JSON.stringify({ error: 'Text is required' }),
        { 
          status: 400, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      )
    }

    let embedding;
    
    if (provider === 'gemini') {
      // Use Google Gemini for embeddings
      const geminiApiKey = Deno.env.get('GOOGLE_API_KEY');
      if (!geminiApiKey) {
        throw new Error('Google API key not configured');
      }
      
      const response = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key=${geminiApiKey}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            model: 'models/text-embedding-004',
            content: {
              parts: [{
                text: text
              }]
            },
            taskType: 'RETRIEVAL_DOCUMENT'
          })
        }
      );
      
      if (!response.ok) {
        throw new Error(`Gemini API error: ${response.statusText}`);
      }
      
      const data = await response.json();
      embedding = data.embedding?.values || [];
      
    } else {
      // Fallback: Create a simple hash-based embedding
      const encoder = new TextEncoder();
      const data = encoder.encode(text);
      const hashBuffer = await crypto.subtle.digest('SHA-256', data);
      const hashArray = new Uint8Array(hashBuffer);
      
      // Convert to float array and normalize
      embedding = Array.from(hashArray, byte => (byte / 255.0) * 2 - 1);
      
      // Pad or truncate to 1536 dimensions
      while (embedding.length < 1536) {
        embedding.push(0.0);
      }
      embedding = embedding.slice(0, 1536);
    }

    // Store in Supabase
    const { data, error } = await supabaseClient
      .from('knowledge_base')
      .insert({
        content: text,
        embedding_vector: embedding,
        metadata: {
          provider: provider,
          created_at: new Date().toISOString()
        }
      })

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { 
          status: 500, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      )
    }

    return new Response(
      JSON.stringify({ 
        data, 
        embedding_length: embedding.length,
        provider: provider 
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    )

  } catch (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { 
        status: 500, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    )
  }
})