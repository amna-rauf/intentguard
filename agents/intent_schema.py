
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


IntentName = Literal[
    "low_stock_products",
    "best_selling_products",
    "unpaid_orders",
    "sales_summary",
    "customer_history",
    "unsupported",
]

Operation = Literal["read", "write", "delete"]

Target = Literal[
    "customers",
    "products",
    "orders",
    "sales",
    "none",
]

TimePeriod = Literal[
    "today",
    "this_week",
    "this_month",
    "all_time",
]


class IntentResult(BaseModel):
    """Strict validation for AI-generated intent data."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    intent: IntentName
    operation: Operation
    target: Target

    threshold: int | None = Field(default=None, ge=1, le=1000)
    customer_name: str | None = Field(default=None, max_length=60)
    time_period: TimePeriod | None = None

    needs_clarification: bool
    clarification_question: str | None = None

    reason: str = Field(min_length=1, max_length=300)

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Customer name cannot be empty")
        return value

    @field_validator("clarification_question")
    @classmethod
    def validate_question(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Clarification question cannot be empty")
        return value

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Reason cannot be empty")
        return value

    @model_validator(mode="after")
    def validate_intent_requirements(self):

        if self.needs_clarification:
            if not self.clarification_question:
                raise ValueError(
                    "A clarification question is required"
                )

        if self.intent == "customer_history":
            if not self.customer_name and not self.needs_clarification:
                raise ValueError(
                    "Customer name is required"
                )

        if self.intent == "sales_summary":
            if not self.time_period and not self.needs_clarification:
                raise ValueError(
                    "Sales time period is required"
                )

        return self


def validate_intent(data: dict) -> dict:
    """Validate untrusted AI output and return normalized data."""

    validated = IntentResult.model_validate(data)

    result = validated.model_dump()

    # Only read operations can use approved database queries.
    result["blocked"] = result["operation"] != "read"

    if result["blocked"]:
        result["intent"] = "unsupported"

    return result
