"""
Data models for Storage Facility Underwriting
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class UnitType(str, Enum):
    """Storage unit type"""
    CLIMATE_CONTROLLED = "cc"
    NON_CLIMATE = "nc"


class StorageUnit(BaseModel):
    """Individual storage unit model"""
    width: int = Field(..., description="Unit width in feet")
    length: int = Field(..., description="Unit length in feet")
    type: UnitType = Field(..., description="Climate controlled or not")
    sqft: int = Field(..., description="Square footage")
    units_count: int = Field(..., description="Number of units of this size")
    occupied_units: int = Field(..., description="Number of occupied units")
    tenant_rate: float = Field(..., description="Monthly rental rate")
    market_rate: Optional[float] = Field(None, description="Market rate from comps")

    @validator('sqft', always=True)
    def calculate_sqft(cls, v, values):
        """Calculate sqft from width and length if not provided"""
        if v is None and 'width' in values and 'length' in values:
            return values['width'] * values['length']
        return v

    @property
    def occupancy_rate(self) -> float:
        """Calculate occupancy rate"""
        if self.units_count == 0:
            return 0
        return self.occupied_units / self.units_count

    @property
    def monthly_revenue(self) -> float:
        """Calculate monthly revenue"""
        return self.occupied_units * self.tenant_rate

    @property
    def annual_revenue(self) -> float:
        """Calculate annual revenue"""
        return self.monthly_revenue * 12

    @property
    def label(self) -> str:
        """Generate unit label"""
        return f"{self.width}x{self.length} {self.type.value}"


class UnitMix(BaseModel):
    """Collection of storage units (current or pro forma)"""
    units: List[StorageUnit] = Field(..., description="List of storage units")

    @property
    def total_units(self) -> int:
        """Total number of units"""
        return sum(u.units_count for u in self.units)

    @property
    def total_sqft(self) -> int:
        """Total square footage"""
        return sum(u.sqft * u.units_count for u in self.units)

    @property
    def total_occupied(self) -> int:
        """Total occupied units"""
        return sum(u.occupied_units for u in self.units)

    @property
    def overall_occupancy(self) -> float:
        """Overall occupancy rate"""
        if self.total_units == 0:
            return 0
        return self.total_occupied / self.total_units

    @property
    def gross_potential_income(self) -> float:
        """Annual GPI at 100% occupancy"""
        return sum(u.units_count * u.tenant_rate * 12 for u in self.units)

    @property
    def effective_gross_income(self) -> float:
        """Annual EGI based on current occupancy"""
        return sum(u.annual_revenue for u in self.units)


class TaxInfo(BaseModel):
    """Property tax information"""
    parcel_ids: List[str] = Field(..., description="List of parcel IDs")
    county: str = Field(..., description="County name")
    state: str = Field(..., description="State abbreviation")
    owner: Optional[str] = Field(None, description="Current owner name")
    acreage: Optional[float] = Field(None, description="Total acreage")
    market_value: float = Field(..., description="Current market value")
    assessed_value: float = Field(..., description="Current assessed value")
    current_taxes: float = Field(..., description="Current annual taxes")
    tax_year: Optional[int] = Field(None, description="Tax year")

    @property
    def assessed_ratio(self) -> float:
        """Calculate assessed to market ratio"""
        if self.market_value == 0:
            return 0
        return self.assessed_value / self.market_value

    @property
    def effective_tax_rate(self) -> float:
        """Calculate effective tax rate"""
        if self.assessed_value == 0:
            return 0
        return self.current_taxes / self.assessed_value

    def calculate_new_tax(self, purchase_price: float) -> float:
        """Calculate tax on new purchase price"""
        new_assessed = purchase_price * self.assessed_ratio
        return new_assessed * self.effective_tax_rate


class PNLLineItem(BaseModel):
    """P&L line item"""
    description: str = Field(..., description="Line item description")
    category: str = Field(..., description="Standardized category")
    amount: float = Field(..., description="Dollar amount")
    is_revenue: bool = Field(False, description="True if revenue item")


class PNLData(BaseModel):
    """P&L data structure"""
    line_items: List[PNLLineItem] = Field(..., description="All P&L line items")

    @property
    def total_revenue(self) -> float:
        """Calculate total revenue"""
        return sum(item.amount for item in self.line_items if item.is_revenue)

    @property
    def total_expenses(self) -> float:
        """Calculate total expenses"""
        return sum(abs(item.amount) for item in self.line_items if not item.is_revenue)

    @property
    def net_operating_income(self) -> float:
        """Calculate NOI"""
        return self.total_revenue - self.total_expenses

    def get_category_total(self, category: str) -> float:
        """Get total for a specific category"""
        return sum(item.amount for item in self.line_items
                  if item.category == category)


class CompetitorUnit(BaseModel):
    """Competitor unit rate data"""
    facility_name: str = Field(..., description="Competitor facility name")
    width: int = Field(..., description="Unit width")
    length: int = Field(..., description="Unit length")
    type: UnitType = Field(..., description="Unit type")
    rate: float = Field(..., description="Monthly rate")

    @property
    def sqft(self) -> int:
        """Calculate square footage"""
        return self.width * self.length

    @property
    def rate_per_sf(self) -> float:
        """Calculate rate per square foot"""
        if self.sqft == 0:
            return 0
        return self.rate / self.sqft

    @property
    def label(self) -> str:
        """Generate unit label"""
        return f"{self.width}x{self.length} {self.type.value}"


class CompetitorData(BaseModel):
    """Competitor facility data"""
    name: str = Field(..., description="Facility name")
    address: Optional[str] = Field(None, description="Facility address")
    distance: Optional[float] = Field(None, description="Distance in miles")
    website: Optional[str] = Field(None, description="Facility website")
    units: List[CompetitorUnit] = Field(..., description="Unit rates")
    scraped_at: datetime = Field(default_factory=datetime.now)
    data_quality: str = Field("medium", description="Data quality assessment")

    @property
    def unit_count(self) -> int:
        """Number of unit sizes available"""
        return len(self.units)

    def get_rate_for_size(self, width: int, length: int,
                          unit_type: UnitType) -> Optional[float]:
        """Get rate for specific unit size and type"""
        for unit in self.units:
            if (unit.width == width and unit.length == length and
                unit.type == unit_type):
                return unit.rate
        return None


class MarketAnalysis(BaseModel):
    """Market rate analysis results"""
    target_facility: str = Field(..., description="Target facility name")
    competitors_analyzed: int = Field(..., description="Number of competitors")
    search_radius: float = Field(..., description="Search radius in miles")
    unit_rates: Dict[str, Dict[str, float]] = Field(...,
        description="Market rates by unit size")

    def get_market_rate(self, unit_label: str) -> Optional[float]:
        """Get average market rate for unit size"""
        if unit_label in self.unit_rates:
            return self.unit_rates[unit_label].get('average')
        return None


class DebtAssumptions(BaseModel):
    """Debt financing assumptions"""
    ltv: float = Field(0.7, description="Loan to value ratio")
    interest_rate: float = Field(0.055, description="Annual interest rate")
    amortization_years: int = Field(30, description="Amortization period in years")
    interest_only_months: int = Field(0, description="Interest-only period in months")

    def calculate_loan_amount(self, purchase_price: float) -> float:
        """Calculate loan amount based on LTV"""
        return purchase_price * self.ltv

    def calculate_monthly_payment(self, loan_amount: float) -> float:
        """Calculate monthly debt service"""
        if self.interest_rate == 0:
            return 0

        monthly_rate = self.interest_rate / 12
        num_payments = self.amortization_years * 12

        if monthly_rate == 0:
            return loan_amount / num_payments

        # Standard amortization formula
        payment = loan_amount * (monthly_rate * (1 + monthly_rate)**num_payments) / \
                 ((1 + monthly_rate)**num_payments - 1)

        return payment


class InvestmentAssumptions(BaseModel):
    """Investment analysis assumptions"""
    purchase_price: float = Field(..., description="Purchase price")
    capex: float = Field(0, description="Capital expenditures")
    closing_costs: float = Field(0, description="Closing costs")
    revenue_expense_escalator: float = Field(0.03, description="Annual escalation")
    exit_cap_rate: float = Field(0.075, description="Exit cap rate")
    hold_period_months: int = Field(60, description="Hold period in months")
    months_to_stabilization: int = Field(18, description="Months to stabilize")

    @property
    def total_acquisition_cost(self) -> float:
        """Calculate total acquisition cost"""
        return self.purchase_price + self.capex + self.closing_costs


class FacilityModel(BaseModel):
    """Complete facility underwriting model"""
    # Basic Information
    name: str = Field(..., description="Facility name")
    address: str = Field(..., description="Facility address")
    city: str = Field(..., description="City")
    state: str = Field(..., description="State")
    zip_code: str = Field(..., description="ZIP code")

    # Unit Mix
    current_unit_mix: UnitMix = Field(..., description="Current unit mix")
    pro_forma_unit_mix: Optional[UnitMix] = Field(None, description="Pro forma unit mix")

    # Financials
    tax_info: TaxInfo = Field(..., description="Tax information")
    pnl_data: Optional[PNLData] = Field(None, description="P&L data")

    # Market Analysis
    market_analysis: Optional[MarketAnalysis] = Field(None, description="Market analysis")
    competitors: List[CompetitorData] = Field([], description="Competitor data")

    # Investment Assumptions
    investment: InvestmentAssumptions = Field(..., description="Investment assumptions")
    debt: DebtAssumptions = Field(..., description="Debt assumptions")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @property
    def current_noi(self) -> float:
        """Calculate current NOI"""
        if self.pnl_data:
            return self.pnl_data.net_operating_income
        # Estimate from unit mix if P&L not available
        revenue = self.current_unit_mix.effective_gross_income
        expenses = revenue * 0.35  # Industry standard expense ratio
        return revenue - expenses

    @property
    def stabilized_noi(self) -> float:
        """Calculate stabilized NOI"""
        if self.pro_forma_unit_mix:
            revenue = self.pro_forma_unit_mix.gross_potential_income * 0.9  # 90% stabilized
            expenses = revenue * 0.35  # Industry standard
            return revenue - expenses
        return self.current_noi * 1.1  # 10% increase estimate

    @property
    def in_place_cap_rate(self) -> float:
        """Calculate in-place cap rate"""
        if self.investment.purchase_price == 0:
            return 0
        return self.current_noi / self.investment.purchase_price

    @property
    def stabilized_cap_rate(self) -> float:
        """Calculate stabilized cap rate"""
        if self.investment.purchase_price == 0:
            return 0
        return self.stabilized_noi / self.investment.purchase_price

    @property
    def price_per_sqft(self) -> float:
        """Calculate price per square foot"""
        if self.current_unit_mix.total_sqft == 0:
            return 0
        return self.investment.purchase_price / self.current_unit_mix.total_sqft

    @property
    def price_per_unit(self) -> float:
        """Calculate price per unit"""
        if self.current_unit_mix.total_units == 0:
            return 0
        return self.investment.purchase_price / self.current_unit_mix.total_units

    def calculate_exit_value(self) -> float:
        """Calculate exit value based on stabilized NOI and exit cap"""
        if self.investment.exit_cap_rate == 0:
            return 0
        return self.stabilized_noi / self.investment.exit_cap_rate