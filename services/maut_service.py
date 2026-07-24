from schemas.evaluation_schema import Criteria, SupplierScore, RecaWeightResult, MautRanking, MautResult
from utils.matrix_utils import safe_divide, round_safe
from typing import List

def calculate_maut(criteria: List[Criteria], suppliers: List[SupplierScore], weights: List[RecaWeightResult]) -> MautResult:
    # Build dictionary for weights for easy access
    weight_dict = {w.criteria_code: w.weight for w in weights}
    
    rankings = []
    
    # Pre-calculate min and max for each criteria
    min_max_dict = {}
    for crit in criteria:
        vals = [s.scores.get(crit.code, 0) for s in suppliers]
        min_max_dict[crit.code] = {
            "min": min(vals) if vals else 0,
            "max": max(vals) if vals else 0
        }
        
    for s in suppliers:
        normalized_scores = {}
        weighted_scores = {}
        final_score = 0.0
        
        for crit in criteria:
            x = s.scores.get(crit.code, 0)
            min_j = min_max_dict[crit.code]["min"]
            max_j = min_max_dict[crit.code]["max"]
            w_j = weight_dict.get(crit.code, 0)
            
            # Normalisasi MAUT
            # Jika max_j == min_j, hindari division by zero. Beri nilai 1 jika x == max_j (semua sama)
            if max_j == min_j:
                u_ij = 1.0 if x == max_j else 0.0
            else:
                if crit.attribute.lower() == "benefit":
                    u_ij = safe_divide((x - min_j), (max_j - min_j))
                else: # cost
                    u_ij = safe_divide((max_j - x), (max_j - min_j))
                    
            v_ij = u_ij * w_j
            
            normalized_scores[crit.code] = round_safe(u_ij, 4)
            weighted_scores[crit.code] = round_safe(v_ij, 5)
            final_score += v_ij
            
        rankings.append(MautRanking(
            rank=0, # will be populated later
            supplier_id=s.supplier_id,
            supplier_name=s.supplier_name,
            final_score=round_safe(final_score, 4),
            normalized_scores=normalized_scores,
            weighted_scores=weighted_scores
        ))
        
    # Sort by final_score descending
    rankings.sort(key=lambda r: r.final_score, reverse=True)
    
    # Assign ranks
    for idx, r in enumerate(rankings):
        r.rank = idx + 1
        
    return MautResult(rankings=rankings)
