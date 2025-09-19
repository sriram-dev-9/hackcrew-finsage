"""
Configuration management for Multi-Agent Stock Consultant System
Handles environment variables, API keys, and application settings
"""
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

# Load environment variables from .env file
load_dotenv()


class APIKeys(BaseSettings):
    """API key configuration"""
    google_api_key: str = Field(..., env="GOOGLE_API_KEY")
    finnhub_api_key: str = Field(..., env="FINNHUB_API_KEY")
    perplexity_api_key: str = Field(..., env="PERPLEXITY_API_KEY")
    firecrawl_api_key: str = Field(..., env="FIRECRAWL_API_KEY")
    
    # Optional API keys
    alpha_vantage_api_key: Optional[str] = Field(None, env="ALPHA_VANTAGE_API_KEY")
    news_api_key: Optional[str] = Field(None, env="NEWS_API_KEY")
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Allow extra fields in .env file


class AppConfig(BaseSettings):
    """Application configuration"""
    environment: str = Field("development", env="ENVIRONMENT")
    log_level: str = Field("INFO", env="LOG_LEVEL")
    database_url: str = Field("sqlite:///./stock_consultant.db", env="DATABASE_URL")
    
    # Portfolio settings
    max_portfolio_size: int = Field(50, env="MAX_PORTFOLIO_SIZE")
    default_risk_tolerance: str = Field("moderate", env="DEFAULT_RISK_TOLERANCE")
    default_investment_horizon: str = Field("medium_term", env="DEFAULT_INVESTMENT_HORIZON")
    
    # Rate limiting
    finnhub_rate_limit: int = Field(60, env="FINNHUB_RATE_LIMIT")
    perplexity_rate_limit: int = Field(20, env="PERPLEXITY_RATE_LIMIT")
    firecrawl_rate_limit: int = Field(100, env="FIRECRAWL_RATE_LIMIT")
    
    # Cache settings
    cache_expiry_minutes: int = Field(15, env="CACHE_EXPIRY_MINUTES")
    enable_caching: bool = Field(True, env="ENABLE_CACHING")
    
    # Security
    session_secret_key: str = Field("default-secret-key", env="SESSION_SECRET_KEY")
    session_expiry_hours: int = Field(24, env="SESSION_EXPIRY_HOURS")
    user_data_retention_days: int = Field(90, env="USER_DATA_RETENTION_DAYS")
    anonymize_data: bool = Field(True, env="ANONYMIZE_DATA")
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Allow extra fields in .env file


class ModelConfig:
    """LLM model configuration"""
    
    # Primary models for different tasks
    MODELS = {
        "portfolio_analysis": {
            "provider": "google",
            "model": "gemini-2.5-flash",
            "temperature": 0.3,
            "max_tokens": 2048
        },
        "news_analysis": {
            "provider": "google", 
            "model": "gemini-2.5-flash",
            "temperature": 0.2,
            "max_tokens": 1024
        },
        "technical_analysis": {
            "provider": "google",
            "model": "gemini-2.5-flash", 
            "temperature": 0.1,
            "max_tokens": 1024
        },
        "risk_assessment": {
            "provider": "google",
            "model": "gemini-2.5-flash",
            "temperature": 0.2,
            "max_tokens": 1024
        },
        "recommendation_engine": {
            "provider": "google",
            "model": "gemini-2.5-flash",
            "temperature": 0.3,
            "max_tokens": 2048
        }
    }
    
    @staticmethod
    def get_model_config(task: str) -> Dict[str, Any]:
        """Get model configuration for specific task"""
        return ModelConfig.MODELS.get(task, ModelConfig.MODELS["portfolio_analysis"])


class RiskConfig:
    """Risk assessment configuration"""
    
    RISK_LEVELS = {
        "conservative": {
            "max_single_stock_weight": 0.15,  # 15% max per stock
            "max_sector_weight": 0.25,        # 25% max per sector
            "min_diversification_score": 8.0,
            "volatility_threshold": 0.20,     # 20% max volatility
            "preferred_sectors": ["utilities", "consumer_staples", "healthcare"]
        },
        "moderate": {
            "max_single_stock_weight": 0.20,  # 20% max per stock
            "max_sector_weight": 0.35,        # 35% max per sector  
            "min_diversification_score": 6.0,
            "volatility_threshold": 0.30,     # 30% max volatility
            "preferred_sectors": ["technology", "healthcare", "financials", "industrials"]
        },
        "aggressive": {
            "max_single_stock_weight": 0.30,  # 30% max per stock
            "max_sector_weight": 0.50,        # 50% max per sector
            "min_diversification_score": 4.0,
            "volatility_threshold": 0.50,     # 50% max volatility
            "preferred_sectors": ["technology", "growth", "small_cap", "emerging_markets"]
        }
    }
    
    @staticmethod
    def get_risk_config(risk_tolerance: str) -> Dict[str, Any]:
        """Get risk configuration for specific tolerance level"""
        return RiskConfig.RISK_LEVELS.get(risk_tolerance, RiskConfig.RISK_LEVELS["moderate"])


class TechnicalConfig:
    """Technical analysis configuration"""
    
    INDICATORS = {
        "momentum": ["RSI", "MACD", "Stochastic", "Williams_R"],
        "trend": ["SMA_20", "SMA_50", "SMA_200", "EMA_12", "EMA_26"],
        "volatility": ["Bollinger_Bands", "ATR", "VIX"],
        "volume": ["Volume_SMA", "OBV", "Volume_Profile"]
    }
    
    TIMEFRAMES = {
        "short_term": {"days": 30, "intervals": ["1d", "1h"]},
        "medium_term": {"days": 90, "intervals": ["1d", "1wk"]}, 
        "long_term": {"days": 365, "intervals": ["1d", "1wk", "1mo"]}
    }


# Global configuration instances
try:
    api_keys = APIKeys()
    app_config = AppConfig()
    print("Configuration loaded successfully")
except Exception as e:
    print(f"Configuration error: {e}")
    print("Please check your .env file and ensure all required API keys are set")
    api_keys = None
    app_config = None


def get_api_key(service: str) -> Optional[str]:
    """Get API key for specific service"""
    if not api_keys:
        return None
        
    key_mapping = {
        "google": api_keys.google_api_key,
        "gemini": api_keys.google_api_key,
        "finnhub": api_keys.finnhub_api_key,
        "perplexity": api_keys.perplexity_api_key,
        "firecrawl": api_keys.firecrawl_api_key,
        "alpha_vantage": api_keys.alpha_vantage_api_key,
        "news": api_keys.news_api_key
    }
    
    return key_mapping.get(service.lower())


def validate_config() -> bool:
    """Validate that all required configuration is present"""
    if not api_keys or not app_config:
        return False
    
    required_keys = [
        api_keys.google_api_key,
        api_keys.finnhub_api_key,
        api_keys.perplexity_api_key,
        api_keys.firecrawl_api_key
    ]
    
    return all(key for key in required_keys)


def validate_api_keys() -> list:
    """
    Validate API keys and return list of missing keys.
    Used by main.py to check prerequisites.
    
    Returns:
        List of missing environment variable names
    """
    missing_keys = []
    
    # Check required API keys
    required_env_vars = [
        "GOOGLE_API_KEY",
        "FINNHUB_API_KEY", 
        "PERPLEXITY_API_KEY",
        "FIRECRAWL_API_KEY"
    ]
    
    for env_var in required_env_vars:
        if not os.getenv(env_var):
            missing_keys.append(env_var)
    
    return missing_keys


# Export configuration
__all__ = [
    "api_keys",
    "app_config", 
    "ModelConfig",
    "RiskConfig",
    "TechnicalConfig",
    "get_api_key",
    "validate_config",
    "validate_api_keys"
]