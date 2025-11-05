#!/usr/bin/env python3
"""
AI Helper Utility for Gemini and Claude Integration
Provides unified interface for AI operations in the workspace
"""

import os
import json
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging
from datetime import datetime

# Optional imports for AI providers
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import anthropic
    CLAUDE_AVAILABLE = True
except ImportError:
    CLAUDE_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AIHelper:
    def __init__(self, provider: str = None):
        self.provider = provider or os.getenv('DEFAULT_AI_PROVIDER', 'gemini')
        self.gemini_client = None
        self.claude_client = None
        
        if self.provider == 'gemini' and GEMINI_AVAILABLE:
            self._init_gemini()
        elif self.provider == 'claude' and CLAUDE_AVAILABLE:
            self._init_claude()
        else:
            logger.warning(f"AI provider '{self.provider}' not available")
    
    def _init_gemini(self):
        """Initialize Google Gemini"""
        try:
            api_key = os.getenv('GOOGLE_API_KEY')
            if api_key:
                genai.configure(api_key=api_key)
                self.gemini_client = genai
                logger.info("Gemini client initialized")
            else:
                logger.error("GOOGLE_API_KEY not found in environment")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
    
    def _init_claude(self):
        """Initialize Anthropic Claude"""
        try:
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                self.claude_client = anthropic.Anthropic(api_key=api_key)
                logger.info("Claude client initialized")
            else:
                logger.error("ANTHROPIC_API_KEY not found in environment")
        except Exception as e:
            logger.error(f"Failed to initialize Claude: {e}")
    
    def generate_text(self, prompt: str, max_tokens: int = 1000) -> Optional[str]:
        """Generate text using the configured AI provider"""
        try:
            if self.provider == 'gemini' and self.gemini_client:
                model = self.gemini_client.GenerativeModel(
                    model_name=os.getenv('GEMINI_MODEL', 'gemini-1.5-pro')
                )
                response = model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=0.7
                    )
                )
                return response.text
                
            elif self.provider == 'claude' and self.claude_client:
                response = self.claude_client.messages.create(
                    model=os.getenv('CLAUDE_MODEL', 'claude-3-5-sonnet-20241022'),
                    max_tokens=max_tokens,
                    temperature=0.7,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.content[0].text
            
            else:
                logger.error("No AI client available")
                return None
                
        except Exception as e:
            logger.error(f"Failed to generate text: {e}")
            return None
    
    def analyze_code(self, code: str, language: str = "python") -> Dict:
        """Analyze code for quality, patterns, and suggestions"""
        prompt = f"""
        Analyze the following {language} code and provide insights:

        ```{language}
        {code}
        ```

        Please provide analysis in JSON format with the following structure:
        {{
            "quality_score": <1-10>,
            "strengths": ["list of good practices"],
            "issues": ["list of potential problems"],
            "suggestions": ["list of improvement suggestions"],
            "complexity": "low|medium|high",
            "patterns": ["list of design patterns identified"]
        }}
        """
        
        response = self.generate_text(prompt, max_tokens=1500)
        
        if response:
            try:
                # Extract JSON from response
                start = response.find('{')
                end = response.rfind('}') + 1
                if start != -1 and end != 0:
                    json_str = response[start:end]
                    return json.loads(json_str)
            except Exception as e:
                logger.error(f"Failed to parse code analysis response: {e}")
        
        return {
            "quality_score": 5,
            "strengths": [],
            "issues": ["Analysis failed"],
            "suggestions": ["Unable to analyze code"],
            "complexity": "unknown",
            "patterns": []
        }
    
    def generate_documentation(self, project_name: str, description: str, 
                             code_files: List[str] = None) -> str:
        """Generate project documentation"""
        prompt = f"""
        Generate comprehensive documentation for a project called "{project_name}".
        
        Project Description: {description}
        
        Please create a detailed README.md file that includes:
        1. Project overview and purpose
        2. Installation instructions
        3. Usage examples
        4. API documentation (if applicable)
        5. Contributing guidelines
        6. License information
        
        Use proper Markdown formatting and make it professional and clear.
        """
        
        if code_files:
            prompt += f"\n\nKey files in the project: {', '.join(code_files)}"
        
        return self.generate_text(prompt, max_tokens=2000) or "# Project Documentation\n\nDocumentation generation failed."
    
    def suggest_improvements(self, project_description: str, current_status: str) -> List[str]:
        """Suggest project improvements based on current status"""
        prompt = f"""
        Given this project description: "{project_description}"
        Current status: "{current_status}"
        
        Suggest 5-10 specific improvements or next steps that would enhance this project.
        Focus on practical, actionable suggestions.
        
        Return as a simple list, one suggestion per line, starting with "- ".
        """
        
        response = self.generate_text(prompt, max_tokens=800)
        
        if response:
            suggestions = []
            for line in response.split('\n'):
                line = line.strip()
                if line.startswith('-') or line.startswith('•'):
                    suggestions.append(line.lstrip('- •').strip())
            return suggestions
        
        return ["Unable to generate suggestions"]
    
    def explain_error(self, error_message: str, context: str = "") -> str:
        """Explain an error and suggest solutions"""
        prompt = f"""
        Explain this error message and provide solutions:
        
        Error: {error_message}
        
        Context: {context}
        
        Please provide:
        1. What this error means in simple terms
        2. Common causes of this error
        3. Step-by-step solutions to fix it
        4. How to prevent it in the future
        
        Keep the explanation clear and practical.
        """
        
        return self.generate_text(prompt, max_tokens=1200) or "Unable to explain error."
    
    def generate_commit_message(self, changes_summary: str) -> str:
        """Generate a good commit message based on changes"""
        prompt = f"""
        Generate a concise, descriptive git commit message for these changes:
        
        {changes_summary}
        
        Follow conventional commit format if possible (feat:, fix:, docs:, etc.)
        Keep it under 50 characters for the title.
        """
        
        response = self.generate_text(prompt, max_tokens=100)
        
        if response:
            # Extract the first line as the commit message
            first_line = response.split('\n')[0].strip()
            # Remove quotes if present
            first_line = first_line.strip('"\'')
            return first_line
        
        return "Update project files"
    
    def is_available(self) -> bool:
        """Check if AI client is available and working"""
        if self.provider == 'gemini':
            return self.gemini_client is not None
        elif self.provider == 'claude':
            return self.claude_client is not None
        return False

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="AI Helper Utility")
    parser.add_argument('--provider', choices=['gemini', 'claude'], 
                       help='AI provider to use')
    parser.add_argument('--generate', type=str, 
                       help='Generate text from prompt')
    parser.add_argument('--analyze-code', type=str, 
                       help='Analyze code file')
    parser.add_argument('--language', type=str, default='python',
                       help='Programming language for code analysis')
    parser.add_argument('--docs', nargs=2, metavar=('NAME', 'DESC'),
                       help='Generate documentation for project')
    parser.add_argument('--explain-error', type=str,
                       help='Explain an error message')
    parser.add_argument('--test', action='store_true',
                       help='Test AI connectivity')
    
    args = parser.parse_args()
    
    ai = AIHelper(args.provider)
    
    if args.test:
        if ai.is_available():
            print(f"✅ {ai.provider.title()} AI is available and working")
            # Test with a simple prompt
            response = ai.generate_text("Hello! Please respond with 'AI is working correctly.'")
            if response:
                print(f"Test response: {response}")
        else:
            print(f"❌ {ai.provider.title()} AI is not available")
    
    elif args.generate:
        response = ai.generate_text(args.generate)
        if response:
            print(response)
        else:
            print("Failed to generate response")
    
    elif args.analyze_code:
        try:
            with open(args.analyze_code, 'r', encoding='utf-8') as f:
                code = f.read()
            
            analysis = ai.analyze_code(code, args.language)
            print(json.dumps(analysis, indent=2))
            
        except FileNotFoundError:
            print(f"File not found: {args.analyze_code}")
        except Exception as e:
            print(f"Error analyzing code: {e}")
    
    elif args.docs:
        name, description = args.docs
        docs = ai.generate_documentation(name, description)
        print(docs)
    
    elif args.explain_error:
        explanation = ai.explain_error(args.explain_error)
        print(explanation)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()