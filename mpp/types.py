"""
Pydantic models for the MPP (Machine Payments Protocol) layer.
"""
from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class PaymentAccept(BaseModel):
    """One accepted payment method inside a 402 response."""

    network: str = Field(description="Blockchain network, e.g. 'ton-testnet'")
    recipient: str = Field(description="Wallet address that must receive the payment")
    amount: str = Field(description="Required amount in the smallest unit (nanoTON)")
    asset: str = Field(default="TON", description="Asset symbol")
    description: str = Field(default="", description="Human-readable description")


class PaymentRequired(BaseModel):
    """HTTP 402 response body per the x402 / MPP spec."""

    x402Version: int = 1
    accepts: List[PaymentAccept]
    endpoint: str = Field(description="The endpoint the agent tried to call")
    validFor: int = Field(description="Seconds this payment window is valid")
    error: str = Field(default="payment_required")


class PaymentProof(BaseModel):
    """Payload the agent sends in X-Payment-Proof header."""

    txHash: str = Field(description="On-chain transaction hash (base64)")
    network: str = Field(default="ton-testnet")
    lt: Optional[int] = Field(default=None, description="Logical time (for TON tx lookup)")


class VerificationResult(BaseModel):
    """Internal result of verifying a payment proof."""

    valid: bool
    reason: str
    amount_nano: Optional[str] = None
    sender: Optional[str] = None
    utime: Optional[int] = None


class ErrorCode(str, Enum):
    PAYMENT_REQUIRED = "payment_required"
    INVALID_PROOF = "invalid_payment_proof"
    VERIFICATION_FAILED = "payment_verification_failed"
    TX_ALREADY_USED = "transaction_already_used"
    RATE_LIMITED = "rate_limited"
    UPSTREAM_ERROR = "upstream_error"
    INTERNAL_ERROR = "internal_error"
