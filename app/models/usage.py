from datetime import datetime, timezone
from app import db


class Usage(db.Model):
    """Registro de uso/geração com IA."""
    __tablename__ = "usages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=True, index=True)
    
    # Detalhes da geração
    module = db.Column(db.String(30), nullable=False)       # docs, data, produtividade, conteudo
    tool = db.Column(db.String(50), nullable=False)         # contrato, analise, ata, post_social...
    input_text = db.Column(db.Text, nullable=False)
    output_text = db.Column(db.Text, nullable=False)
    
    # Tokens consumidos (para controle de custo)
    input_tokens = db.Column(db.Integer, default=0)
    output_tokens = db.Column(db.Integer, default=0)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    # Relacionamentos
    user = db.relationship("User", back_populates="usages")
    team = db.relationship("Team", back_populates="usages")

    def to_dict(self):
        return {
            "id": self.id,
            "module": self.module,
            "tool": self.tool,
            "input_preview": self.input_text[:100] + "..." if len(self.input_text) > 100 else self.input_text,
            "output_preview": self.output_text[:150] + "..." if len(self.output_text) > 150 else self.output_text,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
