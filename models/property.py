from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

class DealType(Enum):
    LIQUIDATION = "liquidation"
    ADMINISTRATION = "administration"
    INSOLVENCY = "insolvency"
    VOLUNTARY_ARRANGEMENT = "voluntary_arrangement"
    BANKRUPTCY = "bankruptcy"

class PropertyType(Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    MIXED_USE = "mixed_use"
    LAND = "land"
    UNKNOWN = "unknown"

@dataclass
class DealScore:
    """Score for evaluating the quality of a real estate deal"""
    overall_score: float  # 0-100
    price_score: float    # 0-100
    location_score: float # 0-100
    urgency_score: float  # 0-100
    risk_score: float     # 0-100
    potential_savings: float  # Estimated savings in GBP
    factors: Dict[str, Any]   # Detailed scoring factors
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class Property:
    """Real estate property model"""
    id: Optional[int] = None
    company_name: str = ""
    company_number: str = ""
    location: str = ""
    rooms: int = 1
    price: float = 0.0
    original_price: Optional[float] = None
    status: str = "Unknown"
    deal_type: str = "liquidation"
    property_type: PropertyType = PropertyType.UNKNOWN
    description: str = ""
    scraped_at: datetime = None
    deal_score: Optional[DealScore] = None
    
    # Additional fields for property details
    square_feet: Optional[float] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    parking_spaces: Optional[int] = None
    year_built: Optional[int] = None
    condition: str = "Unknown"
    
    # Financial information
    estimated_market_value: Optional[float] = None
    discount_percentage: Optional[float] = None
    monthly_rent_potential: Optional[float] = None
    
    # Contact information
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    
    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.now()
        
        # Calculate discount if we have original price
        if self.original_price and self.price > 0:
            self.discount_percentage = ((self.original_price - self.price) / self.original_price) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert property to dictionary"""
        data = asdict(self)
        
        # Handle datetime serialization
        if self.scraped_at:
            data['scraped_at'] = self.scraped_at.isoformat()
        
        # Handle enum serialization
        if self.property_type:
            data['property_type'] = self.property_type.value
        
        # Handle deal score
        if self.deal_score:
            data['deal_score'] = self.deal_score.to_dict()
        
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Property':
        """Create property from dictionary"""
        # Handle datetime deserialization
        if 'scraped_at' in data and isinstance(data['scraped_at'], str):
            data['scraped_at'] = datetime.fromisoformat(data['scraped_at'])
        
        # Handle enum deserialization
        if 'property_type' in data and isinstance(data['property_type'], str):
            data['property_type'] = PropertyType(data['property_type'])
        
        # Handle deal score
        if 'deal_score' in data and isinstance(data['deal_score'], dict):
            data['deal_score'] = DealScore(**data['deal_score'])
        
        return cls(**data)
    
    def calculate_price_per_room(self) -> float:
        """Calculate price per room"""
        if self.rooms > 0 and self.price > 0:
            return self.price / self.rooms
        return 0.0
    
    def calculate_price_per_sqft(self) -> float:
        """Calculate price per square foot"""
        if self.square_feet and self.square_feet > 0 and self.price > 0:
            return self.price / self.square_feet
        return 0.0
    
    def get_discount_amount(self) -> float:
        """Get the absolute discount amount"""
        if self.original_price and self.price > 0:
            return self.original_price - self.price
        return 0.0
    
    def is_good_deal(self, threshold_score: float = 70.0) -> bool:
        """Check if this is a good deal based on score"""
        if self.deal_score:
            return self.deal_score.overall_score >= threshold_score
        return False
    
    def get_deal_summary(self) -> Dict[str, Any]:
        """Get a summary of the deal"""
        return {
            'company_name': self.company_name,
            'location': self.location,
            'rooms': self.rooms,
            'price': self.price,
            'discount_percentage': self.discount_percentage,
            'deal_score': self.deal_score.overall_score if self.deal_score else 0,
            'potential_savings': self.deal_score.potential_savings if self.deal_score else 0,
            'is_good_deal': self.is_good_deal()
        } 