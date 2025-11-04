"""Survey-specific Pydantic models."""

from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


class SurveyResponse(BaseModel):
    """Model for a survey response."""

    # Basic information
    full_name: str | None = Field(default=None, description="Full name of respondent")
    email: EmailStr | None = Field(default=None, description="Email address")
    phone: str | None = Field(default=None, description="Phone number")

    # Date fields
    submission_date: date | None = Field(default=None, description="Submission date")
    birth_date: date | None = Field(default=None, description="Birth date")

    # Address fields
    address: str | None = Field(default=None, description="Full address")
    city: str | None = Field(default=None, description="City")
    postal_code: str | None = Field(default=None, description="Postal code")

    # Additional data
    custom_fields: dict[str, str] = Field(
        default_factory=dict, description="Additional custom fields"
    )

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CustomerForm(BaseModel):
    """Model for a customer information form."""

    # Required fields
    customer_id: str | None = Field(default=None, description="Customer ID")
    company_name: str | None = Field(default=None, description="Company name")

    # Contact information
    contact_person: str | None = Field(default=None, description="Contact person name")
    email: EmailStr | None = Field(default=None, description="Email address")
    phone: str | None = Field(default=None, description="Phone number")

    # Business information
    industry: str | None = Field(default=None, description="Industry/sector")
    employee_count: int | None = Field(default=None, description="Number of employees")

    # Additional notes
    notes: str | None = Field(default=None, description="Additional notes")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
