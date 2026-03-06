from pydantic import BaseModel, Field
from typing import List, Literal

Threat = Literal["Spoofing","Tampering","Repudiation","Information Disclosure","Denial of Service","Elevation of Privilege"]
Risk = Literal["Low","Medium","High"]

class StrideItem(BaseModel):
    component_id: str
    component_type: str
    threat: Threat
    risk: Risk
    why: str
    mitigations: List[str] = Field(default_factory=list)

class Vulnerability(BaseModel):
    name: str
    impact: str
    fix: str

class VulnBlock(BaseModel):
    component_id: str
    component_type: str
    items: List[Vulnerability] = Field(default_factory=list)

class AnalysisResponse(BaseModel):
    stride: List[StrideItem]
    vulnerabilities: List[VulnBlock]
    top_risks: List[str]
    notes: List[str] = Field(default_factory=list)