"""
Model factory for creating LLM instances
Supports Google Gemini models with configurable parameters
"""
from typing import Dict, Any, Union, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from .config import get_api_key, ModelConfig


class LLMFactory:
    """Factory for creating and managing LLM instances"""
    
    _instances: Dict[str, ChatGoogleGenerativeAI] = {}
    
    @staticmethod
    def create_model(
        task: str = "portfolio_analysis",
        model_config: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> ChatGoogleGenerativeAI:
        """
        Create LLM model for specific task.
        
        Args:
            task: Task name (portfolio_analysis, news_analysis, etc.)
            model_config: Optional model configuration override
            **kwargs: Additional model parameters
            
        Returns:
            Configured ChatGoogleGenerativeAI instance
        """
        # Get configuration for task
        if model_config is None:
            model_config = ModelConfig.get_model_config(task)
        
        # Merge with any additional kwargs
        config = {**model_config, **kwargs}
        
        # Create cache key
        cache_key = f"{task}_{config.get('model')}_{config.get('temperature')}"
        
        # Return cached instance if available
        if cache_key in LLMFactory._instances:
            return LLMFactory._instances[cache_key]
        
        # Get API key
        api_key = get_api_key("google")
        if not api_key:
            raise ValueError("Google API key not found. Please set GOOGLE_API_KEY in .env file")
        
        # Create new instance
        model = ChatGoogleGenerativeAI(
            model=config.get("model", "gemini-2.5-flash"),
            temperature=config.get("temperature", 0.3),
            max_tokens=config.get("max_tokens", 2048),
            google_api_key=api_key
        )
        
        # Cache and return
        LLMFactory._instances[cache_key] = model
        return model
    
    @staticmethod
    def get_portfolio_analysis_model() -> ChatGoogleGenerativeAI:
        """Get model optimized for portfolio analysis"""
        return LLMFactory.create_model("portfolio_analysis")
    
    @staticmethod
    def get_news_analysis_model() -> ChatGoogleGenerativeAI:
        """Get model optimized for news analysis"""
        return LLMFactory.create_model("news_analysis")
    
    @staticmethod
    def get_technical_analysis_model() -> ChatGoogleGenerativeAI:
        """Get model optimized for technical analysis"""
        return LLMFactory.create_model("technical_analysis")
    
    @staticmethod
    def get_risk_assessment_model() -> ChatGoogleGenerativeAI:
        """Get model optimized for risk assessment"""
        return LLMFactory.create_model("risk_assessment")
    
    @staticmethod
    def get_recommendation_engine_model() -> ChatGoogleGenerativeAI:
        """Get model optimized for generating recommendations"""
        return LLMFactory.create_model("recommendation_engine")
    
    @staticmethod
    def clear_cache():
        """Clear all cached model instances"""
        LLMFactory._instances.clear()
    
    @staticmethod
    def get_cached_models() -> Dict[str, str]:
        """Get list of cached model instances"""
        return {key: str(model) for key, model in LLMFactory._instances.items()}


# Convenience functions for backward compatibility
def create_model(task: str = "portfolio_analysis", **kwargs) -> ChatGoogleGenerativeAI:
    """Create model for specific task (convenience function)"""
    return LLMFactory.create_model(task, **kwargs)


def get_portfolio_model() -> ChatGoogleGenerativeAI:
    """Get portfolio analysis model (convenience function)"""
    return LLMFactory.get_portfolio_analysis_model()


def get_news_model() -> ChatGoogleGenerativeAI:
    """Get news analysis model (convenience function)"""
    return LLMFactory.get_news_analysis_model()


def get_technical_model() -> ChatGoogleGenerativeAI:
    """Get technical analysis model (convenience function)"""
    return LLMFactory.get_technical_analysis_model()


def get_risk_model() -> ChatGoogleGenerativeAI:
    """Get risk assessment model (convenience function)"""
    return LLMFactory.get_risk_assessment_model()


def get_recommendation_model() -> ChatGoogleGenerativeAI:
    """Get recommendation engine model (convenience function)"""
    return LLMFactory.get_recommendation_engine_model()


def get_tracking_model() -> ChatGoogleGenerativeAI:
    """Get usage tracking model (convenience function)"""
    return LLMFactory.get_recommendation_engine_model()  # Reuse recommendation model


# Export main classes and functions
__all__ = [
    "LLMFactory",
    "create_model", 
    "get_portfolio_model",
    "get_news_model",
    "get_technical_model",
    "get_risk_model",
    "get_recommendation_model",
    "get_tracking_model"
]