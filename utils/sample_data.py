import asyncio
import random
from datetime import datetime, timedelta
from typing import List

from models.property import Property, PropertyType, DealScore
from database.database import DatabaseManager

class SampleDataGenerator:
    def __init__(self):
        self.db_manager = DatabaseManager()
        
        # Sample company names
        self.company_names = [
            "London Property Holdings Ltd",
            "Mayfair Real Estate Group",
            "Chelsea Property Management",
            "Kensington Investments Ltd",
            "Notting Hill Estates",
            "Hampstead Property Co",
            "Islington Real Estate Ltd",
            "Camden Property Holdings",
            "Shoreditch Development Co",
            "Brixton Property Group",
            "Stratford Investments Ltd",
            "Croydon Real Estate Ltd",
            "Greenwich Property Co",
            "Hackney Estates Ltd",
            "Lambeth Property Holdings"
        ]
        
        # Sample locations with their average prices
        self.locations = {
            "Mayfair, London": {"avg_price": 500000, "score": 100},
            "Belgravia, London": {"avg_price": 450000, "score": 95},
            "Chelsea, London": {"avg_price": 400000, "score": 90},
            "Kensington, London": {"avg_price": 350000, "score": 85},
            "Notting Hill, London": {"avg_price": 300000, "score": 80},
            "Hampstead, London": {"avg_price": 250000, "score": 75},
            "Islington, London": {"avg_price": 200000, "score": 70},
            "Camden, London": {"avg_price": 180000, "score": 65},
            "Shoreditch, London": {"avg_price": 160000, "score": 60},
            "Brixton, London": {"avg_price": 140000, "score": 55},
            "Stratford, London": {"avg_price": 120000, "score": 50},
            "Croydon, London": {"avg_price": 100000, "score": 45},
            "Greenwich, London": {"avg_price": 130000, "score": 52},
            "Hackney, London": {"avg_price": 150000, "score": 58},
            "Lambeth, London": {"avg_price": 135000, "score": 54}
        }
        
        # Deal types
        self.deal_types = ["liquidation", "administration", "insolvency", "voluntary_arrangement"]
        
        # Property types
        self.property_types = [PropertyType.RESIDENTIAL, PropertyType.COMMERCIAL, PropertyType.MIXED_USE]
        
    async def generate_sample_data(self, num_properties: int = 100):
        """Generate sample property data"""
        await self.db_manager.initialize()
        
        properties = []
        
        for i in range(num_properties):
            property_obj = self._create_sample_property(i)
            properties.append(property_obj)
            
            # Save to database
            await self.db_manager.save_property(property_obj)
            
            if (i + 1) % 10 == 0:
                print(f"Generated {i + 1} properties...")
        
        print(f"Successfully generated {len(properties)} sample properties!")
        return properties
    
    def _create_sample_property(self, index: int) -> Property:
        """Create a single sample property"""
        company_name = random.choice(self.company_names)
        location = random.choice(list(self.locations.keys()))
        location_data = self.locations[location]
        
        # Generate realistic property data
        rooms = random.randint(1, 8)
        avg_price_per_room = location_data["avg_price"]
        
        # Add some variation to prices
        price_variation = random.uniform(0.7, 1.3)
        base_price = avg_price_per_room * rooms * price_variation
        
        # Apply discount for liquidation deals
        discount_percentage = random.uniform(10, 50)
        current_price = base_price * (1 - discount_percentage / 100)
        
        # Create property
        property_obj = Property(
            company_name=company_name,
            company_number=f"SC{random.randint(100000, 999999)}",
            location=location,
            rooms=rooms,
            price=round(current_price, 2),
            original_price=round(base_price, 2),
            status=random.choice(["Liquidation", "Administration", "Insolvency"]),
            deal_type=random.choice(self.deal_types),
            property_type=random.choice(self.property_types),
            description=f"Property in {location} available due to {random.choice(self.deal_types)} proceedings.",
            square_feet=random.randint(500, 3000),
            bedrooms=random.randint(1, rooms),
            bathrooms=random.randint(1, 3),
            parking_spaces=random.randint(0, 2),
            year_built=random.randint(1900, 2020),
            condition=random.choice(["Good", "Fair", "Excellent", "Needs Work"]),
            estimated_market_value=round(base_price, 2),
            discount_percentage=round(discount_percentage, 1),
            monthly_rent_potential=round(current_price * 0.005, 2),  # 0.5% of property value
            contact_name=f"Contact {index + 1}",
            contact_phone=f"020 {random.randint(7000, 7999)} {random.randint(1000, 9999)}",
            contact_email=f"contact{index + 1}@example.com",
            scraped_at=datetime.now() - timedelta(days=random.randint(0, 30))
        )
        
        # Calculate deal score
        property_obj.deal_score = self._calculate_deal_score(property_obj, location_data)
        
        return property_obj
    
    def _calculate_deal_score(self, property: Property, location_data: dict) -> DealScore:
        """Calculate a realistic deal score"""
        # Price score based on discount
        price_score = min(100, 50 + (property.discount_percentage or 0) * 1.5)
        
        # Location score
        location_score = location_data["score"]
        
        # Urgency score based on deal type
        urgency_scores = {
            "liquidation": 90,
            "administration": 85,
            "insolvency": 80,
            "voluntary_arrangement": 70
        }
        urgency_score = urgency_scores.get(property.deal_type, 50)
        
        # Risk score (lower is better)
        risk_score = random.uniform(20, 60)
        
        # Overall score
        overall_score = (
            price_score * 0.35 +
            location_score * 0.25 +
            urgency_score * 0.20 +
            (100 - risk_score) * 0.20
        )
        
        # Potential savings
        potential_savings = property.original_price - property.price if property.original_price else 0
        
        return DealScore(
            overall_score=round(overall_score, 1),
            price_score=round(price_score, 1),
            location_score=round(location_score, 1),
            urgency_score=round(urgency_score, 1),
            risk_score=round(risk_score, 1),
            potential_savings=round(potential_savings, 2),
            factors={
                "discount_percentage": f"{property.discount_percentage:.1f}%",
                "location_quality": location_data["score"],
                "deal_urgency": property.deal_type,
                "price_per_room": f"£{property.calculate_price_per_room():,.0f}"
            }
        )

async def main():
    """Main function to generate sample data"""
    generator = SampleDataGenerator()
    
    print("Generating sample real estate liquidation data...")
    print("This will create realistic property listings for testing the application.")
    
    try:
        properties = await generator.generate_sample_data(100)
        print(f"\n✅ Successfully generated {len(properties)} sample properties!")
        print("You can now run the application and see the sample data.")
        
    except Exception as e:
        print(f"❌ Error generating sample data: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main()) 