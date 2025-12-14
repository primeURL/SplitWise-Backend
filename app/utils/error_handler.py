from typing import Any, Optional, Dict
from fastapi import HTTPException, status

def common_error_handler(e: Exception, context: str = "Operation") -> None:
    """
    Common error handler that processes exceptions and raises appropriate HTTPExceptions.
    
    Args:
        e: The exception that occurred
        context: Description of the operation context (e.g., "Login", "Registration")
        
    Raises:
        HTTPException: 
            - Re-raises existing HTTPExceptions
            - Raises 500 Internal Server Error for unknown exceptions
    """
    # If it's already an HTTPException, wrap its detail in a structured format
    if isinstance(e, HTTPException):
        # Allow structured details to pass through if already present
        if isinstance(e.detail, dict):
            raise e
            
        raise HTTPException(
            status_code=e.status_code,
            detail={
                "message": e.detail,
                "status_code": e.status_code,
                "error": True
            }
        )
    
    # Log the error (in a real app, use a logger)
    print(f"Error during {context}: {str(e)}")
    
    # Return 500 for unhandled exceptions
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={
            "message": f"{context} failed",
            "details": str(e),
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "error": True
        }
    )
