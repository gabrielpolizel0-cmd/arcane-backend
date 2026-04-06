from datetime import datetime, timezone
from app import db


class Team(db.Model):
    """Modelo de time/empresa."""
    __tablename__ = "teams"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    plan = db.Column(db.String(20), default="starter", nullable=False)
    
    # Limites
    max_members = db.Column(db.Integer, default=3)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relacionamentos
    members = db.relationship("User", back_populates="team", lazy="dynamic")
    usages = db.relationship("Usage", back_populates="team", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "plan": self.plan,
            "max_members": self.max_members,
            "member_count": self.members.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
