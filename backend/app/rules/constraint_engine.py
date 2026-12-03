"""Deterministic Constraint Validation Engine for Supply Chain Disruption Response.

Enforces zero-tolerance deterministic validation checks as mandated in BRD Section 4 (Node 5):
1. Stock Availability Check
2. Delivery Lead Time Compliance Check
3. Approved Spending Limit Check
4. Supplier Allowlist & Compliance Check

Every check produces structured audit telemetry recording:
- constraint_type
- input_value
- observed_value
- threshold_value
- is_passed
- violation_details

Rule: A scenario with ANY failed constraint is marked infeasible (Zero-Tolerance Feasibility).
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class ConstraintCheckResult:
    """Result of a single deterministic validation check."""
    constraint_type: str
    input_value: str
    observed_value: str
    threshold_value: str
    is_passed: bool
    violation_details: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DeterministicConstraintEngine:
    """Deterministic constraint validation engine with zero-tolerance business rules."""

    @staticmethod
    def validate_stock(
        scenario_quantity: int,
        required_units: int,
        current_stock_on_hand: int = 0,
        safety_stock: int = 0
    ) -> ConstraintCheckResult:
        """Validate stock availability against demand requirements.
        
        Formula: Total Available = Proposed Order Quantity + Current Stock on Hand
        Rule: Total Available >= Required Units
        """
        scenario_qty = max(0, int(scenario_quantity))
        req_units = max(0, int(required_units))
        stock_on_hand = max(0, int(current_stock_on_hand))
        total_available = scenario_qty + stock_on_hand

        is_passed = total_available >= req_units
        violation = (
            None if is_passed 
            else f"Stock deficit of {req_units - total_available:,} units (Required: {req_units:,}, Available: {total_available:,} [Order: {scenario_qty:,} + On-Hand: {stock_on_hand:,}])."
        )

        return ConstraintCheckResult(
            constraint_type="STOCK",
            input_value=f"{scenario_qty:,} units ordered",
            observed_value=f"{total_available:,} units total available ({stock_on_hand:,} stock on hand + {scenario_qty:,} ordered)",
            threshold_value=f">={req_units:,} units required to prevent line starvation",
            is_passed=is_passed,
            violation_details=violation
        )

    @staticmethod
    def validate_lead_time(
        scenario_lead_time_days: int,
        target_delivery_days: int
    ) -> ConstraintCheckResult:
        """Validate projected delivery lead time against target delivery window.
        
        Rule: Projected Delivery Days <= Target Delivery Days
        """
        lead_time = max(0, int(scenario_lead_time_days))
        target_days = max(0, int(target_delivery_days))

        is_passed = lead_time <= target_days
        violation = (
            None if is_passed
            else f"Projected delivery of {lead_time} days exceeds target window of {target_days} days by {lead_time - target_days} day(s)."
        )

        return ConstraintCheckResult(
            constraint_type="LEAD_TIME",
            input_value=f"{lead_time} days",
            observed_value=f"{lead_time} days estimated end-to-end transit and customs handling",
            threshold_value=f"<={target_days} days maximum allowed before line starvation",
            is_passed=is_passed,
            violation_details=violation
        )

    @staticmethod
    def validate_spend_limit(
        estimated_cost: float,
        max_approved_budget: float
    ) -> ConstraintCheckResult:
        """Validate total procurement cost against approved financial spending ceiling.
        
        Rule: Estimated Cost <= Max Approved Budget
        """
        cost = max(0.0, float(estimated_cost))
        budget = max(0.0, float(max_approved_budget))

        is_passed = cost <= budget
        violation = (
            None if is_passed
            else f"Estimated cost of ${cost:,.2f} exceeds approved budget ceiling of ${budget:,.2f} by ${cost - budget:,.2f}."
        )

        return ConstraintCheckResult(
            constraint_type="SPEND_LIMIT",
            input_value=f"${cost:,.2f}",
            observed_value=f"${cost:,.2f} total estimated procurement and freight expense",
            threshold_value=f"<=${budget:,.2f} maximum approved financial budget",
            is_passed=is_passed,
            violation_details=violation
        )

    @staticmethod
    def validate_supplier_allowlist(
        proposed_supplier_name: str,
        candidate_suppliers: List[Dict[str, Any]]
    ) -> ConstraintCheckResult:
        """Validate proposed supplier against enterprise Approved Vendor List (AVL).
        
        Rule: Supplier must exist in records and have is_allowlisted == True.
        """
        name = (proposed_supplier_name or "").strip()
        supplier_map = {s.get("name", "").strip().lower(): s for s in candidate_suppliers}
        matched_sup = supplier_map.get(name.lower())

        if not matched_sup:
            is_passed = False
            violation = f"Proposed supplier '{name}' is not registered in the Supplier Directory."
            observed = "NOT_REGISTERED in enterprise supplier system"
        else:
            is_allowlisted = bool(matched_sup.get("is_allowlisted", False))
            is_passed = is_allowlisted
            observed = f"Status: {'ACTIVE / APPROVED' if is_allowlisted else 'UNAPPROVED / PROVISIONAL'}"
            violation = (
                None if is_passed
                else f"Supplier '{name}' is not on the Approved Vendor List (AVL) per Section 7.1 of Master Services Agreement."
            )

        return ConstraintCheckResult(
            constraint_type="SUPPLIER_ALLOWLIST",
            input_value=name,
            observed_value=observed,
            threshold_value="Supplier must be ACTIVE on Approved Vendor List (AVL)",
            is_passed=is_passed,
            violation_details=violation
        )

    @classmethod
    def validate_scenario(
        cls,
        scenario: Dict[str, Any],
        disruption_payload: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Run all 4 deterministic checks on a single scenario.
        
        Returns:
            Tuple of (is_feasible: bool, checks: List[Dict[str, Any]])
        """
        required_units = disruption_payload.get("required_units", 1000)
        target_days = disruption_payload.get("target_delivery_days", 7)
        budget = disruption_payload.get("max_approved_budget", 50000.0)

        inv = context.get("inventory", {})
        current_stock = inv.get("current_stock", 0)
        safety_stock = inv.get("safety_stock", 0)
        candidate_suppliers = context.get("candidate_suppliers", [])

        # Execute 4 deterministic checks
        stock_check = cls.validate_stock(
            scenario_quantity=scenario.get("quantity", 0),
            required_units=required_units,
            current_stock_on_hand=current_stock,
            safety_stock=safety_stock
        )

        lead_time_check = cls.validate_lead_time(
            scenario_lead_time_days=scenario.get("lead_time_days", 0),
            target_delivery_days=target_days
        )

        spend_check = cls.validate_spend_limit(
            estimated_cost=scenario.get("estimated_cost", 0.0),
            max_approved_budget=budget
        )

        allowlist_check = cls.validate_supplier_allowlist(
            proposed_supplier_name=scenario.get("proposed_supplier_name", ""),
            candidate_suppliers=candidate_suppliers
        )

        all_checks = [stock_check, lead_time_check, spend_check, allowlist_check]
        is_feasible = all(check.is_passed for check in all_checks)
        checks_data = [check.to_dict() for check in all_checks]

        return is_feasible, checks_data

    @classmethod
    def validate_all(
        cls,
        scenarios: List[Dict[str, Any]],
        disruption_payload: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate a collection of response scenarios and partition into feasible/infeasible."""
        validation_results = {}
        feasible_scenarios = []
        infeasible_scenarios = []

        for scenario in scenarios:
            s_name = scenario.get("scenario_name", "Unnamed Scenario")
            is_feasible, checks = cls.validate_scenario(scenario, disruption_payload, context)

            scenario["is_feasible"] = is_feasible
            scenario["constraint_results"] = checks
            validation_results[s_name] = checks

            if is_feasible:
                feasible_scenarios.append(scenario)
            else:
                infeasible_scenarios.append(scenario)

        return {
            "validation_results": validation_results,
            "feasible_scenarios": feasible_scenarios,
            "infeasible_scenarios": infeasible_scenarios
        }
