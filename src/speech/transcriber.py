"""
Speech-to-Text with Whisper

Supports both OpenAI Whisper API and local whisper for transcription.
"""

import os
import tempfile
from pathlib import Path
from typing import Optional
import asyncio


class WhisperTranscriber:
    """
    Transcribe audio using Whisper.
    
    Supports:
    - OpenAI Whisper API (cloud)
    - Local whisper (openai-whisper package)
    - whisper.cpp via command line
    """
    
    def __init__(
        self,
        mode: str = "auto",  # "openai", "local", "auto"
        model: str = "whisper-1",  # For OpenAI API
        local_model: str = "base",  # For local: tiny, base, small, medium, large
    ):
        self.mode = mode
        self.model = model
        self.local_model = local_model
        self._local_whisper = None
        self._openai_client = None
        
        # Auto-detect available backend
        if mode == "auto":
            self.mode = self._detect_backend()
    
    def _detect_backend(self) -> str:
        """Detect which Whisper backend is available"""
        # Check for OpenAI API key first (fastest)
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        
        # Check for local whisper
        try:
            import whisper
            return "local"
        except ImportError:
            pass
        
        # Fallback - will error when used
        return "none"
    
    async def transcribe(self, audio_data: bytes, format: str = "webm") -> str:
        """
        Transcribe audio bytes to text.
        
        Args:
            audio_data: Raw audio bytes
            format: Audio format (webm, wav, mp3, etc.)
            
        Returns:
            Transcribed text
        """
        if self.mode == "openai":
            return await self._transcribe_openai(audio_data, format)
        elif self.mode == "local":
            return await self._transcribe_local(audio_data, format)
        else:
            raise RuntimeError("No Whisper backend available. Set OPENAI_API_KEY or install openai-whisper.")
    
    async def _transcribe_openai(self, audio_data: bytes, format: str) -> str:
        """Transcribe using OpenAI Whisper API"""
        try:
            import openai
            
            if self._openai_client is None:
                self._openai_client = openai.AsyncOpenAI(
                    api_key=os.getenv("OPENAI_API_KEY")
                )
            
            # Write to temp file (API requires file)
            suffix = f".{format}" if not format.startswith(".") else format
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(audio_data)
                temp_path = f.name
            
            try:
                with open(temp_path, "rb") as audio_file:
                    response = await self._openai_client.audio.transcriptions.create(
                        model=self.model,
                        file=audio_file,
                        language="en",
                    )
                return response.text
            finally:
                os.unlink(temp_path)
                
        except Exception as e:
            raise RuntimeError(f"OpenAI Whisper transcription failed: {e}")
    
    async def _transcribe_local(self, audio_data: bytes, format: str) -> str:
        """Transcribe using local whisper model"""
        try:
            import whisper
            
            # Load model on first use
            if self._local_whisper is None:
                self._local_whisper = whisper.load_model(self.local_model)
            
            # Write to temp file
            suffix = f".{format}" if not format.startswith(".") else format
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(audio_data)
                temp_path = f.name
            
            try:
                # Run in thread pool to not block async
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,
                    lambda: self._local_whisper.transcribe(temp_path)
                )
                return result["text"].strip()
            finally:
                os.unlink(temp_path)
                
        except ImportError:
            raise RuntimeError("Local whisper not installed. Run: pip install openai-whisper")
        except Exception as e:
            raise RuntimeError(f"Local Whisper transcription failed: {e}")


# Global singleton
_transcriber: Optional[WhisperTranscriber] = None


def get_transcriber() -> WhisperTranscriber:
    """Get or create the global transcriber instance"""
    global _transcriber
    if _transcriber is None:
        _transcriber = WhisperTranscriber(mode="auto")
    return _transcriber
