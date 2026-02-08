from typing import Dict, Any
import re
from models.property import Property, DealScore

class DealAnalyzer:
    def __init__(self):
        # London area codes and their relative values
        self.london_areas = {
            'mayfair': 100, 'belgravia': 95, 'chelsea': 90, 'kensington': 85,
            'notting hill': 80, 'hampstead': 75, 'islington': 70, 'camden': 65,
            'shoreditch': 60, 'brixton': 55, 'stratford': 50, 'croydon': 45
        }
        
        # Average prices per room by area (GBP)
        self.avg_prices_per_room = {
            'mayfair': 500000, 'belgravia': 450000, 'chelsea': 400000,
            'kensington': 350000, 'notting hill': 300000, 'hampstead': 250000,
            'islington': 200000, 'camden': 180000, 'shoreditch': 160000,
            'brixton': 140000, 'stratford': 120000, 'croydon': 100000
        }
    
    def calculate_deal_score(self, property: Property) -> DealScore:
        """Calculate a comprehensive deal score for a property"""
        factors = {}
        
        # Price score (0-100)
        price_score = self._calculate_price_score(property, factors)
        
        # Location score (0-100)
        location_score = self._calculate_location_score(property, factors)
        
        # Urgency score (0-100)
        urgency_score = self._calculate_urgency_score(property, factors)
        
        # Risk score (0-100, lower is better)
        risk_score = self._calculate_risk_score(property, factors)
        
        # Overall score (weighted average)
        overall_score = (
            price_score * 0.35 +
            location_score * 0.25 +
            urgency_score * 0.20 +
            (100 - risk_score) * 0.20
        )
        
        # Calculate potential savings
        potential_savings = self._calculate_potential_savings(property, factors)
        
        return DealScore(
            overall_score=round(overall_score, 1),
            price_score=round(price_score, 1),
            location_score=round(location_score, 1),
            urgency_score=round(urgency_score, 1),
            risk_score=round(risk_score, 1),
            potential_savings=potential_savings,
            factors=factors
        )
    
    def _calculate_price_score(self, property: Property, factors: Dict[str, Any]) -> float:
        """Calculate price attractiveness score"""
        score = 50  # Base score
        
        if property.price <= 0:
            factors['price_score'] = 'No price information'
            return 0
        
        # Compare to average prices for the area
        area = self._identify_area(property.location.lower())
        if area and area in self.avg_prices_per_room:
            avg_price = self.avg_prices_per_room[area]
            price_per_room = property.calculate_price_per_room()
            
            if price_per_room > 0:
                discount_vs_avg = ((avg_price - price_per_room) / avg_price) * 100
                
                if discount_vs_avg > 50:
                    score = 100
                elif discount_vs_avg > 30:
                    score = 85
                elif discount_vs_avg > 20:
                    score = 70
                elif discount_vs_avg > 10:
                    score = 60
                elif discount_vs_avg > 0:
                    score = 50
                else:
                    score = max(0, 50 - abs(discount_vs_avg))
                
                factors['price_discount_vs_avg'] = f"{discount_vs_avg:.1f}%"
        
        # Consider discount percentage if available
        if property.discount_percentage:
            if property.discount_percentage > 50:
                score += 20
            elif property.discount_percentage > 30:
                score += 15
            elif property.discount_percentage > 20:
                score += 10
            elif property.discount_percentage > 10:
                score += 5
            
            factors['discount_percentage'] = f"{property.discount_percentage:.1f}%"
        
        # Consider absolute price
        if property.price < 100000:
            score += 10  # Very affordable
        elif property.price < 200000:
            score += 5   # Affordable
        
        factors['price_score'] = f"Score: {score:.1f}"
        return min(100, score)
    
    def _calculate_location_score(self, property: Property, factors: Dict[str, Any]) -> float:
        """Calculate location attractiveness score"""
        score = 50  # Base score
        
        location_lower = property.location.lower()
        area = self._identify_area(location_lower)
        
        if area and area in self.london_areas:
            score = self.london_areas[area]
            factors['area_identified'] = area
        else:
            # Try to identify area from address
            for area_name, area_score in self.london_areas.items():
                if area_name in location_lower:
                    score = area_score
                    factors['area_identified'] = area_name
                    break
        
        # Additional location factors
        if any(keyword in location_lower for keyword in ['zone 1', 'central', 'westminster']):
            score += 10
        elif any(keyword in location_lower for keyword in ['zone 2', 'inner']):
            score += 5
        
        if any(keyword in location_lower for keyword in ['tube', 'underground', 'station']):
            score += 5
        
        factors['location_score'] = f"Score: {score:.1f}"
        return min(100, score)
    
    def _calculate_urgency_score(self, property: Property, factors: Dict[str, Any]) -> float:
        """Calculate urgency score based on deal type and status"""
        score = 50  # Base score
        
        # Deal type urgency
        deal_type_urgency = {
            'liquidation': 90,
            'administration': 85,
            'insolvency': 80,
            'voluntary_arrangement': 70,
            'bankruptcy': 75
        }
        
        if property.deal_type in deal_type_urgency:
            score = deal_type_urgency[property.deal_type]
            factors['deal_type_urgency'] = property.deal_type
        
        # Status urgency
        if 'liquidation' in property.status.lower():
            score += 10
        elif 'administration' in property.status.lower():
            score += 8
        elif 'insolvency' in property.status.lower():
            score += 5
        
        factors['urgency_score'] = f"Score: {score:.1f}"
        return min(100, score)
    
    def _calculate_risk_score(self, property: Property, factors: Dict[str, Any]) -> float:
        """Calculate risk score (lower is better)"""
        score = 50  # Base risk
        
        # Company status risk
        if 'liquidation' in property.status.lower():
            score += 20  # Higher risk
        elif 'administration' in property.status.lower():
            score += 15
        elif 'insolvency' in property.status.lower():
            score += 10
        
        # Price risk (very low prices might indicate issues)
        if property.price < 50000 and property.rooms > 1:
            score += 15  # Suspiciously low price
        
        # Location risk
        location_lower = property.location.lower()
        if any(keyword in location_lower for keyword in ['derelict', 'abandoned', 'condemned']):
            score += 25
        
        # Missing information risk
        if not property.description:
            score += 5
        if not property.contact_name:
            score += 5
        
        factors['risk_score'] = f"Score: {score:.1f}"
        return min(100, score)
    
    def _calculate_potential_savings(self, property: Property, factors: Dict[str, Any]) -> float:
        """Calculate potential savings in GBP"""
        if property.original_price and property.price > 0:
            savings = property.original_price - property.price
            factors['potential_savings'] = f"£{savings:,.0f}"
            return savings
        
        # Estimate savings based on area averages
        area = self._identify_area(property.location.lower())
        if area and area in self.avg_prices_per_room:
            avg_price = self.avg_prices_per_room[area]
            estimated_market_value = avg_price * property.rooms
            savings = estimated_market_value - property.price
            factors['estimated_savings'] = f"£{savings:,.0f}"
            return max(0, savings)
        
        return 0
    
    def _identify_area(self, location: str) -> str:
        """Identify London area from location string"""
        for area in self.london_areas.keys():
            if area in location:
                return area
        return None 