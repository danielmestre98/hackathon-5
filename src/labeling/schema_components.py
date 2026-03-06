from pydantic import BaseModel, Field
from typing import List, Literal

ComponentType = Literal[
    "user", "client", "api_gateway", "service", "database",
    "cache", "queue", "storage", "auth", "external_system"
]

class Component(BaseModel):
    type: ComponentType
    label: str = Field(default="", description="Nome textual se existir no diagrama (opcional)")
    bbox: List[int] = Field(..., description="Bounding box em pixels: [x1,y1,x2,y2]")
    confidence: float = Field(..., ge=0.0, le=1.0)

class ComponentsResponse(BaseModel):
    image_width: int
    image_height: int
    components: List[Component]