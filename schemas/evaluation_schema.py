from pydantic import BaseModel, Field
from typing import List, Dict, Union

class Criteria(BaseModel):
    code: str
    name: str
    attribute: str

class SupplierScore(BaseModel):
    supplier_id: int
    supplier_name: str
    scores: Dict[str, float]

class EvaluationRequest(BaseModel):
    evaluation_code: str
    supplier_category: str
    product_group: Union[str, None] = None
    criteria: List[Criteria]
    suppliers: List[SupplierScore]

class RecaWeightResult(BaseModel):
    criteria_code: str
    weight: float

class RecaSteps(BaseModel):
    preference_matrix: List[Dict[str, float]]
    normalized_matrix: List[Dict[str, float]]
    standard_values: List[Dict[str, float]]
    variation_values: List[Dict[str, float]]
    preference_deviation: List[Dict[str, float]]

class RecaResult(BaseModel):
    weights: List[RecaWeightResult]
    steps: RecaSteps

class MautRanking(BaseModel):
    rank: int
    supplier_id: int
    supplier_name: str
    final_score: float
    normalized_scores: Dict[str, float]
    weighted_scores: Dict[str, float]

class MautResult(BaseModel):
    rankings: List[MautRanking]

class EvaluationResponse(BaseModel):
    success: bool
    reca: RecaResult
    maut: MautResult
