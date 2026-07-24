# pyrefly: ignore [missing-import]
from fastapi import FastAPI
# pyrefly: ignore [missing-import]
from pydantic import BaseModel
from typing import List, Dict, Optional
import math

app = FastAPI(title="SPK Supplier Python API")


class CriteriaItem(BaseModel):
    code: str
    name: str
    attribute: str = "benefit"


class SupplierItem(BaseModel):
    supplier_id: int
    supplier_name: str
    scores: Dict[str, Optional[float]]


class EvaluationRequest(BaseModel):
    evaluation_code: Optional[str] = None
    supplier_category: Optional[str] = None
    product_group: Optional[str] = None
    criteria: List[CriteriaItem]
    suppliers: List[SupplierItem]


@app.get("/")
def root():
    return {
        "message": "SPK Supplier Python API is running"
    }


def safe_score(value):
    if value is None:
        return 0.0
    try:
        return float(value)
    except:
        return 0.0


def calculate_reca(criteria, suppliers):
    criteria_codes = [c.code for c in criteria]
    n = len(suppliers)

    if n == 0:
        raise ValueError("Data supplier kosong.")

    # Matriks X
    matrix = []
    for supplier in suppliers:
        row = {}
        for code in criteria_codes:
            row[code] = safe_score(supplier.scores.get(code))
        matrix.append(row)

    # Geometric mean per kriteria
    geometric_means = {}
    for code in criteria_codes:
        values = [max(row[code], 1e-9) for row in matrix]
        product = math.prod(values)
        geometric_means[code] = product ** (1 / n)

    # Preference value: Xij / GMj
    preference_matrix = []
    for supplier, row in zip(suppliers, matrix):
        pref_row = {
            "supplier_id": supplier.supplier_id,
            "supplier_name": supplier.supplier_name,
            "values": {}
        }

        for code in criteria_codes:
            gm = geometric_means[code]
            pref_row["values"][code] = row[code] / gm if gm != 0 else 0

        preference_matrix.append(pref_row)

    # Normalisasi untuk RECA (terhadap PV)
    normalized_matrix = []
    for pref_row in preference_matrix:
        norm_row = {
            "supplier_id": pref_row["supplier_id"],
            "supplier_name": pref_row["supplier_name"],
            "values": {}
        }

        for criterion in criteria:
            code = criterion.code
            # Ambil nilai dari preference_matrix, bukan matrix asli
            values = [r["values"][code] for r in preference_matrix]
            max_val = max(values)
            min_val = min(values)

            pv = pref_row["values"][code]

            if criterion.attribute.lower() == "cost":
                norm_row["values"][code] = min_val / pv if pv != 0 else 0
            else:
                norm_row["values"][code] = pv / max_val if max_val != 0 else 0

        normalized_matrix.append(norm_row)

    # Nilai standar/rata-rata per kriteria
    standard_values = {}
    for code in criteria_codes:
        vals = [row["values"][code] for row in normalized_matrix]
        standard_values[code] = sum(vals) / len(vals)

    # Variasi seperti DEVSQ Excel
    variation_values = {}
    for code in criteria_codes:
        avg = standard_values[code]
        vals = [row["values"][code] for row in normalized_matrix]
        variation_values[code] = sum((v - avg) ** 2 for v in vals)

    # Penyimpangan/preferensi
    preference_deviation = {}
    for code in criteria_codes:
        preference_deviation[code] = abs(1 - variation_values[code])

    total_deviation = sum(preference_deviation.values())

    weights = []
    for criterion in criteria:
        code = criterion.code
        weight = preference_deviation[code] / total_deviation if total_deviation != 0 else 1 / len(criteria_codes)

        weights.append({
            "criteria_code": code,
            "criteria_name": criterion.name,
            "attribute": criterion.attribute,
            "weight": round(weight, 6)
        })

    return {
        "weights": weights,
        "steps": {
            "decision_matrix": matrix,
            "geometric_means": geometric_means,
            "preference_matrix": preference_matrix,
            "normalized_matrix": normalized_matrix,
            "standard_values": standard_values,
            "variation_values": variation_values,
            "preference_deviation": preference_deviation,
            "total_deviation": total_deviation
        }
    }


def calculate_maut(criteria, suppliers, weights):
    criteria_codes = [c.code for c in criteria]
    weight_map = {w["criteria_code"]: w["weight"] for w in weights}

    matrix = []
    for supplier in suppliers:
        row = {}
        for code in criteria_codes:
            row[code] = safe_score(supplier.scores.get(code))
        matrix.append(row)

    rankings = []

    for supplier, row in zip(suppliers, matrix):
        normalized_scores = {}
        weighted_scores = {}
        final_score = 0.0

        for criterion in criteria:
            code = criterion.code
            values = [r[code] for r in matrix]

            min_val = min(values)
            max_val = max(values)
            x = row[code]

            if max_val == min_val:
                normalized = 1.0
            else:
                if criterion.attribute.lower() == "cost":
                    normalized = (max_val - x) / (max_val - min_val)
                else:
                    normalized = (x - min_val) / (max_val - min_val)

            weight = weight_map.get(code, 0)
            weighted = normalized * weight

            normalized_scores[code] = round(normalized, 6)
            weighted_scores[code] = round(weighted, 6)
            final_score += weighted

        rankings.append({
            "supplier_id": supplier.supplier_id,
            "supplier_name": supplier.supplier_name,
            "final_score": round(final_score, 6),
            "normalized_scores": normalized_scores,
            "weighted_scores": weighted_scores
        })

    rankings = sorted(rankings, key=lambda x: x["final_score"], reverse=True)

    for index, item in enumerate(rankings, start=1):
        item["rank"] = index

    return {
        "rankings": rankings
    }


@app.post("/calculate-evaluation")
def calculate_evaluation(payload: EvaluationRequest):
    if not payload.criteria:
        return {
            "success": False,
            "message": "Data kriteria kosong."
        }

    if not payload.suppliers:
        return {
            "success": False,
            "message": "Data supplier kosong."
        }

    reca_result = calculate_reca(payload.criteria, payload.suppliers)
    maut_result = calculate_maut(payload.criteria, payload.suppliers, reca_result["weights"])

    return {
        "success": True,
        "evaluation_code": payload.evaluation_code,
        "supplier_category": payload.supplier_category,
        "product_group": payload.product_group,
        "reca": reca_result,
        "maut": maut_result
    }