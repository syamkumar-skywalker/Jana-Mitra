"""
Jana Mitra — User Profile Models
===================================
Pydantic models for citizen and business owner profiles.
Used for:
    - Scheme eligibility matching
    - Agent context / personalisation
    - Frontend onboarding form validation

Exports:
    UserProfile      — citizen demographic profile
    BusinessProfile   — SME / MSME business profile
"""

from typing import Optional
from enum import Enum

from pydantic import BaseModel, Field


class Gender(str, Enum):
    """Gender options for user profile."""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class IncomeLevel(str, Enum):
    """Annual household income brackets."""
    BELOW_1L = "below_1L"       # Below ₹1 lakh
    L1_TO_3L = "1L_3L"          # ₹1–3 lakh
    L3_TO_5L = "3L_5L"          # ₹3–5 lakh
    ABOVE_5L = "above_5L"       # Above ₹5 lakh


class Category(str, Enum):
    """Social / economic category for scheme eligibility."""
    GENERAL = "general"
    BPL = "bpl"                               # Below Poverty Line
    SC = "sc"                                  # Scheduled Caste
    ST = "st"                                  # Scheduled Tribe
    OBC = "obc"                                # Other Backward Class
    WIDOW = "widow"
    DISABLED = "disabled"
    WOMAN_HEADED_HOUSEHOLD = "woman_headed_household"


# ── Kerala Districts ───────────────────────────────────────────────────────
KERALA_DISTRICTS = [
    "Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha",
    "Kottayam", "Idukki", "Ernakulam", "Thrissur",
    "Palakkad", "Malappuram", "Kozhikode", "Wayanad",
    "Kannur", "Kasaragod",
]


class UserProfile(BaseModel):
    """
    Citizen demographic profile used for scheme eligibility matching.

    All fields are optional at the model level so the onboarding form
    can be filled progressively. Agents check for required fields
    before filtering schemes.
    """

    # ── Demographics ───────────────────────────────────────────────────────
    age: Optional[int] = Field(
        default=None,
        ge=0,
        le=150,
        description="Age of the citizen in years",
    )
    gender: Optional[Gender] = Field(
        default=None,
        description="Gender: male, female, or other",
    )
    occupation: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Current occupation (e.g. farmer, daily worker, homemaker)",
    )
    income_level: Optional[IncomeLevel] = Field(
        default=None,
        description="Annual household income bracket",
    )
    district: Optional[str] = Field(
        default=None,
        description="Kerala district of residence",
    )
    category: Optional[Category] = Field(
        default=None,
        description="Social/economic category (BPL, SC, ST, OBC, etc.)",
    )

    # ── Panchayat Details ──────────────────────────────────────────────────
    panchayat: Optional[str] = Field(
        default=None,
        description="Panchayat or municipality name",
    )
    ward_number: Optional[str] = Field(
        default=None,
        description="Ward number within the panchayat",
    )

    # ── Contact (never sent to third-party services — rule #8) ─────────────
    name: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Full name of the citizen (stored locally only)",
    )
    phone: Optional[str] = Field(
        default=None,
        max_length=15,
        description="Phone number (stored locally only)",
    )
    ration_card: Optional[str] = Field(
        default=None,
        max_length=30,
        description="Ration card number",
    )

    # ── Business fields (for SME users) ────────────────────────────────────
    business_type: Optional[str] = Field(
        default=None,
        description="Type of business (null if not a business owner)",
    )
    annual_turnover: Optional[str] = Field(
        default=None,
        description="Annual business turnover (null if not applicable)",
    )
    export_interest: bool = Field(
        default=False,
        description="Whether the user is interested in exporting",
    )

    @property
    def is_business_owner(self) -> bool:
        """Check if the user has filled in business-related fields."""
        return self.business_type is not None

    @property
    def is_bpl(self) -> bool:
        """Check if user is Below Poverty Line."""
        return self.category == Category.BPL

    @property
    def is_senior_citizen(self) -> bool:
        """Check if user is 60+ years old."""
        return self.age is not None and self.age >= 60

    @property
    def is_widow(self) -> bool:
        """Check if user is categorised as widow."""
        return self.category == Category.WIDOW

    @property
    def is_disabled(self) -> bool:
        """Check if user is categorised as disabled."""
        return self.category == Category.DISABLED

    def to_context_string(self) -> str:
        """
        Format the profile as a human-readable string for inclusion
        in LLM prompts. Only includes non-None fields.
        """
        parts: list[str] = []
        if self.name:
            parts.append(f"Name: {self.name}")
        if self.age is not None:
            parts.append(f"Age: {self.age}")
        if self.gender:
            parts.append(f"Gender: {self.gender.value}")
        if self.occupation:
            parts.append(f"Occupation: {self.occupation}")
        if self.income_level:
            parts.append(f"Income Level: {self.income_level.value}")
        if self.district:
            parts.append(f"District: {self.district}")
        if self.category:
            parts.append(f"Category: {self.category.value}")
        if self.panchayat:
            parts.append(f"Panchayat: {self.panchayat}")
        if self.business_type:
            parts.append(f"Business Type: {self.business_type}")
        if self.annual_turnover:
            parts.append(f"Annual Turnover: {self.annual_turnover}")
        if self.export_interest:
            parts.append("Export Interest: Yes")
        return "\n".join(parts) if parts else "No profile information available"


class BusinessProfile(BaseModel):
    """
    Extended business profile for SME/MSME users.
    Used by the SME agent for compliance and funding queries.
    """

    business_type: str = Field(
        ...,
        description="Type of business (e.g. food processing, textile, IT services)",
    )
    annual_turnover: Optional[str] = Field(
        default=None,
        description="Annual turnover bracket (e.g. 'below_5L', '5L_40L', '40L_5Cr')",
    )
    employee_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of employees in the business",
    )
    district: Optional[str] = Field(
        default=None,
        description="District where the business operates",
    )
    owner_category: Optional[Category] = Field(
        default=None,
        description="Social category of the business owner",
    )
    years_in_operation: Optional[int] = Field(
        default=None,
        ge=0,
        description="How many years the business has been running",
    )
    products_or_services: Optional[str] = Field(
        default=None,
        description="Description of products or services offered",
    )
    export_interest: bool = Field(
        default=False,
        description="Whether the business is interested in exporting",
    )
    has_gst: bool = Field(
        default=False,
        description="Whether the business has GST registration",
    )
    has_udyam: bool = Field(
        default=False,
        description="Whether the business has Udyam registration",
    )
    has_fssai: Optional[bool] = Field(
        default=None,
        description="Whether the business has FSSAI license (relevant for food businesses)",
    )

    def to_context_string(self) -> str:
        """Format business profile for LLM context."""
        parts = [
            f"Business Type: {self.business_type}",
        ]
        if self.annual_turnover:
            parts.append(f"Annual Turnover: {self.annual_turnover}")
        if self.employee_count is not None:
            parts.append(f"Employees: {self.employee_count}")
        if self.district:
            parts.append(f"District: {self.district}")
        if self.owner_category:
            parts.append(f"Owner Category: {self.owner_category.value}")
        if self.years_in_operation is not None:
            parts.append(f"Years in Operation: {self.years_in_operation}")
        if self.products_or_services:
            parts.append(f"Products/Services: {self.products_or_services}")
        parts.append(f"Export Interest: {'Yes' if self.export_interest else 'No'}")
        parts.append(f"GST Registered: {'Yes' if self.has_gst else 'No'}")
        parts.append(f"Udyam Registered: {'Yes' if self.has_udyam else 'No'}")
        if self.has_fssai is not None:
            parts.append(f"FSSAI License: {'Yes' if self.has_fssai else 'No'}")
        return "\n".join(parts)
