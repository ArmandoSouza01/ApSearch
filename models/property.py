from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()

class Property(Base):
    __tablename__ = 'properties'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    site_origin = Column(String(50), nullable=False, index=True)
    price = Column(Float, nullable=False)
    condominium = Column(Float, nullable=True)
    iptu = Column(Float, nullable=True)
    address = Column(String(500), nullable=False)
    neighborhood = Column(String(200), nullable=True, index=True)
    city = Column(String(200), nullable=False, index=True)
    state = Column(String(2), nullable=False)
    bedrooms = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)
    parking_spots = Column(Integer, nullable=True)
    area = Column(Float, nullable=True)
    link = Column(String(1000), nullable=False, unique=True, index=True)
    photos = Column(Text, nullable=True)  # JSON array como string
    description = Column(Text, nullable=True)
    favorite = Column(Integer, default=0, nullable=False)  # 0 = não favorito, 1 = favorito
    notes = Column(Text, nullable=True)  # Observações manuais do usuário
    water = Column(Float, nullable=True)  # Taxa de água
    electricity = Column(Float, nullable=True)  # Taxa de luz
    other_fees = Column(Float, nullable=True)  # Outras taxas
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Converte o objeto para dicionário"""
        photos_list = []
        if self.photos:
            try:
                photos_list = json.loads(self.photos)
            except:
                photos_list = []
        
        return {
            'id': self.id,
            'site_origin': self.site_origin,
            'price': self.price,
            'condominium': self.condominium,
            'iptu': self.iptu,
            'water': self.water,
            'electricity': self.electricity,
            'other_fees': self.other_fees,
            'address': self.address,
            'neighborhood': self.neighborhood,
            'city': self.city,
            'state': self.state,
            'bedrooms': self.bedrooms,
            'bathrooms': self.bathrooms,
            'parking_spots': self.parking_spots,
            'area': self.area,
            'link': self.link,
            'photos': photos_list,
            'description': self.description,
            'favorite': bool(self.favorite),
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'total_price': self.get_total_price()
        }
    
    def get_total_price(self):
        """Calcula o preço total (aluguel + condomínio + IPTU + água + luz + outras taxas)"""
        total = self.price or 0
        if self.condominium:
            total += self.condominium
        if self.iptu:
            total += self.iptu
        if self.water:
            total += self.water
        if self.electricity:
            total += self.electricity
        if self.other_fees:
            total += self.other_fees
        return total
    
    def __repr__(self):
        return f"<Property(id={self.id}, site={self.site_origin}, price={self.price}, city={self.city})>"

