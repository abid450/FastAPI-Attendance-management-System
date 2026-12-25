"""Backward-compatible imports for authentication schemas."""

from app.schemas.auth import (
    RefreshRequest,
    ResendOTPRequest,
    SignupRequest,
    TokenPair,
    UserOut,
    VerifyOTPRequest,
)

__all__ = ["RefreshRequest", "ResendOTPRequest", "SignupRequest", "TokenPair", "UserOut", "VerifyOTPRequest"]