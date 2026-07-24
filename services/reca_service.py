from schemas.evaluation_schema import Criteria, SupplierScore, RecaResult, RecaWeightResult, RecaSteps
from utils.matrix_utils import geometric_mean, safe_divide, devsq, round_safe
from typing import List, Dict

def calculate_reca(criteria: List[Criteria], suppliers: List[SupplierScore]) -> RecaResult:
    # 1. Bentuk matriks X (baris=supplier, kolom=criteria)
    # This is implicitly available in `suppliers`
    
    # 2. Hitung geometric mean setiap kriteria
    gm_values = {}
    for crit in criteria:
        vals = [s.scores.get(crit.code, 0) for s in suppliers]
        gm_values[crit.code] = geometric_mean(vals)
        
    # 3. Hitung nilai preferensi alternatif PV_ij = X_ij / GM_j
    preference_matrix = []
    for s in suppliers:
        pv_row = {"supplier_id": s.supplier_id}
        for crit in criteria:
            x_ij = s.scores.get(crit.code, 0)
            pv_row[crit.code] = safe_divide(x_ij, gm_values[crit.code])
        preference_matrix.append(pv_row)
        
    # 4. Normalisasi matriks PV
    normalized_matrix = []
    for s in suppliers:
        norm_row = {"supplier_id": s.supplier_id}
        pv_row = next(r for r in preference_matrix if r["supplier_id"] == s.supplier_id)
        
        for crit in criteria:
            # get all PVs for this criteria to find min/max
            all_pvs_j = [r[crit.code] for r in preference_matrix]
            max_pv_j = max(all_pvs_j) if all_pvs_j else 1
            min_pv_j = min(all_pvs_j) if all_pvs_j else 1
            
            pv_ij = pv_row[crit.code]
            if crit.attribute.lower() == "benefit":
                norm_row[crit.code] = safe_divide(pv_ij, max_pv_j)
            else: # cost
                norm_row[crit.code] = safe_divide(min_pv_j, pv_ij) if pv_ij != 0 else 0
                
        normalized_matrix.append(norm_row)
        
    # 5. Hitung nilai standar tiap kriteria (Rata-rata normalisasi)
    standard_values_dict = {}
    standard_values_res = []
    for crit in criteria:
        all_norms_j = [r[crit.code] for r in normalized_matrix]
        avg = sum(all_norms_j) / len(all_norms_j) if all_norms_j else 0
        standard_values_dict[crit.code] = avg
        standard_values_res.append({"criteria_code": crit.code, "value": avg})
        
    # 6. Hitung nilai variasi tiap kriteria (DEVSQ)
    variation_values_dict = {}
    variation_values_res = []
    for crit in criteria:
        all_norms_j = [r[crit.code] for r in normalized_matrix]
        v = devsq(all_norms_j, standard_values_dict[crit.code])
        variation_values_dict[crit.code] = v
        variation_values_res.append({"criteria_code": crit.code, "value": v})
        
    # 7. Hitung nilai preferensi/penyimpangan: ABS(1 - nilai variasi)
    preference_dev_dict = {}
    preference_dev_res = []
    for crit in criteria:
        v = abs(1 - variation_values_dict[crit.code])
        preference_dev_dict[crit.code] = v
        preference_dev_res.append({"criteria_code": crit.code, "value": v})
        
    # 8. Hitung bobot kriteria
    total_pref_dev = sum(preference_dev_dict.values())
    weights_res = []
    for crit in criteria:
        w = safe_divide(preference_dev_dict[crit.code], total_pref_dev)
        weights_res.append(RecaWeightResult(criteria_code=crit.code, weight=round_safe(w, 4)))
        
    steps = RecaSteps(
        preference_matrix=preference_matrix,
        normalized_matrix=normalized_matrix,
        standard_values=standard_values_res,
        variation_values=variation_values_res,
        preference_deviation=preference_dev_res
    )
    
    return RecaResult(weights=weights_res, steps=steps)
