"""
PyXA Sentiment Analysis Module

Uses TextBlob (or heuristics) to determine the emotional tone of text.
Maps sentiment to Avatar expressions (Happy, Neutral, Concerned).
"""

try:
    from textblob import TextBlob
    HAS_TEXTBLOB = True
except ImportError:
    HAS_TEXTBLOB = False

class SentimentAnalyzer:
    """
    Analyzes text to determine emotion for the Avatar.
    """
    
    def get_emotion(self, text: str) -> str:
        """
        Returns one of: 'neutral', 'happy', 'concerned', 'thinking'.
        """
        # 1. Strong Keyword Overrides (Heuristic First)
        lower_text = text.lower()
        if any(w in lower_text for w in ["error", "failed", "sorry", "warning", "critical", "unable"]):
            return "concerned"
        if any(w in lower_text for w in ["success", "great", "done", "completed", "happy", "love"]):
            return "happy"
        if any(w in lower_text for w in ["thinking", "analyzing", "checking", "searching"]):
            return "thinking"
            
        # 2. TextBlob Analysis (if available)
        if HAS_TEXTBLOB:
            try:
                polarity = TextBlob(text).sentiment.polarity
                if polarity > 0.3:
                    return "happy"
                elif polarity < -0.3:
                    return "concerned"
            except Exception:
                pass
                
        return "neutral"

# Singleton
sentiment_analyzer = SentimentAnalyzer()
