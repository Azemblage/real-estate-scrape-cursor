import sqlite3
import json
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging

from models.property import Property, DealScore, PropertyType

class DatabaseManager:
    def __init__(self, db_path: str = "real_estate_deals.db"):
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        
    async def initialize(self):
        """Initialize database and create tables"""
        try:
            await self._create_tables()
            self.logger.info("Database initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing database: {str(e)}")
            raise
    
    async def _create_tables(self):
        """Create database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Properties table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT NOT NULL,
                company_number TEXT,
                location TEXT,
                rooms INTEGER DEFAULT 1,
                price REAL DEFAULT 0.0,
                original_price REAL,
                status TEXT,
                deal_type TEXT,
                property_type TEXT,
                description TEXT,
                square_feet REAL,
                bedrooms INTEGER,
                bathrooms INTEGER,
                parking_spaces INTEGER,
                year_built INTEGER,
                condition TEXT,
                estimated_market_value REAL,
                discount_percentage REAL,
                monthly_rent_potential REAL,
                contact_name TEXT,
                contact_phone TEXT,
                contact_email TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                deal_score_data TEXT
            )
        ''')
        
        # Create indexes for better performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_company_name ON properties(company_name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_location ON properties(location)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_price ON properties(price)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_rooms ON properties(rooms)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON properties(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_deal_type ON properties(deal_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_scraped_at ON properties(scraped_at)')
        
        conn.commit()
        conn.close()
    
    async def save_property(self, property: Property) -> bool:
        """Save a property to the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if property already exists
            cursor.execute('''
                SELECT id FROM properties 
                WHERE company_name = ? AND company_number = ? AND location = ?
            ''', (property.company_name, property.company_number, property.location))
            
            existing = cursor.fetchone()
            
            if existing:
                # Update existing property
                await self._update_property(cursor, property, existing[0])
            else:
                # Insert new property
                await self._insert_property(cursor, property)
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving property: {str(e)}")
            return False
    
    async def _insert_property(self, cursor, property: Property):
        """Insert a new property"""
        deal_score_json = json.dumps(property.deal_score.to_dict()) if property.deal_score else None
        
        cursor.execute('''
            INSERT INTO properties (
                company_name, company_number, location, rooms, price, original_price,
                status, deal_type, property_type, description, square_feet, bedrooms,
                bathrooms, parking_spaces, year_built, condition, estimated_market_value,
                discount_percentage, monthly_rent_potential, contact_name, contact_phone,
                contact_email, scraped_at, deal_score_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            property.company_name, property.company_number, property.location,
            property.rooms, property.price, property.original_price, property.status,
            property.deal_type, property.property_type.value, property.description,
            property.square_feet, property.bedrooms, property.bathrooms,
            property.parking_spaces, property.year_built, property.condition,
            property.estimated_market_value, property.discount_percentage,
            property.monthly_rent_potential, property.contact_name,
            property.contact_phone, property.contact_email,
            property.scraped_at.isoformat(), deal_score_json
        ))
    
    async def _update_property(self, cursor, property: Property, property_id: int):
        """Update an existing property"""
        deal_score_json = json.dumps(property.deal_score.to_dict()) if property.deal_score else None
        
        cursor.execute('''
            UPDATE properties SET
                rooms = ?, price = ?, original_price = ?, status = ?, deal_type = ?,
                property_type = ?, description = ?, square_feet = ?, bedrooms = ?,
                bathrooms = ?, parking_spaces = ?, year_built = ?, condition = ?,
                estimated_market_value = ?, discount_percentage = ?,
                monthly_rent_potential = ?, contact_name = ?, contact_phone = ?,
                contact_email = ?, scraped_at = ?, deal_score_data = ?
            WHERE id = ?
        ''', (
            property.rooms, property.price, property.original_price, property.status,
            property.deal_type, property.property_type.value, property.description,
            property.square_feet, property.bedrooms, property.bathrooms,
            property.parking_spaces, property.year_built, property.condition,
            property.estimated_market_value, property.discount_percentage,
            property.monthly_rent_potential, property.contact_name,
            property.contact_phone, property.contact_email,
            property.scraped_at.isoformat(), deal_score_json, property_id
        ))
    
    async def search_properties(
        self,
        location: str = "",
        min_price: float = 0,
        max_price: float = float('inf'),
        min_rooms: int = 1,
        max_rooms: int = 10,
        deal_type: str = "all",
        limit: int = 100
    ) -> List[Property]:
        """Search properties based on criteria"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build query
            query = "SELECT * FROM properties WHERE 1=1"
            params = []
            
            if location:
                query += " AND location LIKE ?"
                params.append(f"%{location}%")
            
            if min_price > 0:
                query += " AND price >= ?"
                params.append(min_price)
            
            if max_price < float('inf'):
                query += " AND price <= ?"
                params.append(max_price)
            
            if min_rooms > 1:
                query += " AND rooms >= ?"
                params.append(min_rooms)
            
            if max_rooms < 10:
                query += " AND rooms <= ?"
                params.append(max_rooms)
            
            if deal_type != "all":
                query += " AND deal_type = ?"
                params.append(deal_type)
            
            query += " ORDER BY price ASC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            properties = []
            for row in rows:
                property_obj = await self._row_to_property(row)
                if property_obj:
                    properties.append(property_obj)
            
            conn.close()
            return properties
            
        except Exception as e:
            self.logger.error(f"Error searching properties: {str(e)}")
            return []
    
    async def get_all_properties(self, limit: int = 1000) -> List[Property]:
        """Get all properties from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM properties ORDER BY scraped_at DESC LIMIT ?', (limit,))
            rows = cursor.fetchall()
            
            properties = []
            for row in rows:
                property_obj = await self._row_to_property(row)
                if property_obj:
                    properties.append(property_obj)
            
            conn.close()
            return properties
            
        except Exception as e:
            self.logger.error(f"Error getting all properties: {str(e)}")
            return []
    
    async def _row_to_property(self, row) -> Optional[Property]:
        """Convert database row to Property object"""
        try:
            # Parse deal score data
            deal_score = None
            if row[23]:  # deal_score_data column
                try:
                    deal_score_data = json.loads(row[23])
                    deal_score = DealScore(**deal_score_data)
                except:
                    pass
            
            property_obj = Property(
                id=row[0],
                company_name=row[1],
                company_number=row[2],
                location=row[3],
                rooms=row[4],
                price=row[5],
                original_price=row[6],
                status=row[7],
                deal_type=row[8],
                property_type=PropertyType(row[9]) if row[9] else PropertyType.UNKNOWN,
                description=row[10],
                square_feet=row[11],
                bedrooms=row[12],
                bathrooms=row[13],
                parking_spaces=row[14],
                year_built=row[15],
                condition=row[16],
                estimated_market_value=row[17],
                discount_percentage=row[18],
                monthly_rent_potential=row[19],
                contact_name=row[20],
                contact_phone=row[21],
                contact_email=row[22],
                scraped_at=datetime.fromisoformat(row[23]) if row[23] else datetime.now(),
                deal_score=deal_score
            )
            
            return property_obj
            
        except Exception as e:
            self.logger.error(f"Error converting row to property: {str(e)}")
            return None
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            stats = {}
            
            # Total properties
            cursor.execute('SELECT COUNT(*) FROM properties')
            stats['total_properties'] = cursor.fetchone()[0]
            
            # Average price
            cursor.execute('SELECT AVG(price) FROM properties WHERE price > 0')
            stats['average_price'] = cursor.fetchone()[0] or 0
            
            # Price range
            cursor.execute('SELECT MIN(price), MAX(price) FROM properties WHERE price > 0')
            min_max = cursor.fetchone()
            stats['min_price'] = min_max[0] or 0
            stats['max_price'] = min_max[1] or 0
            
            # Properties by deal type
            cursor.execute('SELECT deal_type, COUNT(*) FROM properties GROUP BY deal_type')
            stats['by_deal_type'] = dict(cursor.fetchall()) or {}
            
            # Properties by location
            cursor.execute('SELECT location, COUNT(*) FROM properties GROUP BY location ORDER BY COUNT(*) DESC LIMIT 10')
            stats['by_location'] = dict(cursor.fetchall())
            
            # Recent additions
            cursor.execute('SELECT COUNT(*) FROM properties WHERE scraped_at >= datetime("now", "-7 days")')
            stats['recent_additions'] = cursor.fetchone()[0]
            
            conn.close()
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting statistics: {str(e)}")
            return {}
    
    async def delete_old_properties(self, days_old: int = 30):
        """Delete properties older than specified days"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM properties WHERE scraped_at < datetime("now", "-? days")', (days_old,))
            deleted_count = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            self.logger.info(f"Deleted {deleted_count} old properties")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error deleting old properties: {str(e)}")
            return 0 