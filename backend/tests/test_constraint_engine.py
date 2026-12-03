"""Unit and integration tests for the Deterministic Constraint Validation Engine (BRD Node 5)."""
import pytest
from backend.app.rules.constraint_engine import (
    DeterministicConstraintEngine,
    ConstraintCheckResult
)
from backend.app.graph.nodes.constraint_validation import constraint_validation_node


class TestDeterministicConstraintEngine:
    """Test suite for the 4 deterministic constraint checks."""

    # 1. STOCK AVAILABILITY CHECK
    def test_stock_pass_exact(self):
        result = DeterministicConstraintEngine.validate_stock(
            scenario_quantity=1000,
            required_units=1000,
            current_stock_on_hand=0
        )
        assert result.is_passed is True
        assert result.constraint_type == "STOCK"
        assert result.violation_details is None
        assert "1,000" in result.input_value

    def test_stock_pass_with_on_hand_inventory(self):
        result = DeterministicConstraintEngine.validate_stock(
            scenario_quantity=700,
            required_units=1000,
            current_stock_on_hand=400
        )
        assert result.is_passed is True
        assert "1,100" in result.observed_value
        assert result.violation_details is None

    def test_stock_fail_deficit(self):
        result = DeterministicConstraintEngine.validate_stock(
            scenario_quantity=500,
            required_units=1000,
            current_stock_on_hand=200
        )
        assert result.is_passed is False
        assert "Stock deficit of 300 units" in result.violation_details

    # 2. LEAD TIME CHECK
    def test_lead_time_pass_exact(self):
        result = DeterministicConstraintEngine.validate_lead_time(
            scenario_lead_time_days=7,
            target_delivery_days=7
        )
        assert result.is_passed is True
        assert result.constraint_type == "LEAD_TIME"
        assert result.violation_details is None

    def test_lead_time_pass_faster(self):
        result = DeterministicConstraintEngine.validate_lead_time(
            scenario_lead_time_days=4,
            target_delivery_days=7
        )
        assert result.is_passed is True
        assert result.violation_details is None

    def test_lead_time_fail_overdue(self):
        result = DeterministicConstraintEngine.validate_lead_time(
            scenario_lead_time_days=9,
            target_delivery_days=7
        )
        assert result.is_passed is False
        assert "exceeds target window of 7 days by 2 day(s)" in result.violation_details

    # 3. SPEND LIMIT CHECK
    def test_spend_limit_pass_exact(self):
        result = DeterministicConstraintEngine.validate_spend_limit(
            estimated_cost=50000.0,
            max_approved_budget=50000.0
        )
        assert result.is_passed is True
        assert result.constraint_type == "SPEND_LIMIT"
        assert result.violation_details is None

    def test_spend_limit_pass_under_budget(self):
        result = DeterministicConstraintEngine.validate_spend_limit(
            estimated_cost=32500.0,
            max_approved_budget=50000.0
        )
        assert result.is_passed is True
        assert result.violation_details is None

    def test_spend_limit_fail_over_budget(self):
        result = DeterministicConstraintEngine.validate_spend_limit(
            estimated_cost=55200.0,
            max_approved_budget=50000.0
        )
        assert result.is_passed is False
        assert "exceeds approved budget ceiling of $50,000.00 by $5,200.00" in result.violation_details

    # 4. SUPPLIER ALLOWLIST CHECK
    def test_allowlist_pass_active_supplier(self):
        candidates = [
            {"name": "EuroLogix Components", "is_allowlisted": True},
            {"name": "Pacific Horizon Logistics", "is_allowlisted": True}
        ]
        result = DeterministicConstraintEngine.validate_supplier_allowlist(
            proposed_supplier_name="EuroLogix Components",
            candidate_suppliers=candidates
        )
        assert result.is_passed is True
        assert result.constraint_type == "SUPPLIER_ALLOWLIST"
        assert "ACTIVE / APPROVED" in result.observed_value
        assert result.violation_details is None

    def test_allowlist_fail_unapproved_supplier(self):
        candidates = [
            {"name": "Shadow Vendor Inc", "is_allowlisted": False}
        ]
        result = DeterministicConstraintEngine.validate_supplier_allowlist(
            proposed_supplier_name="Shadow Vendor Inc",
            candidate_suppliers=candidates
        )
        assert result.is_passed is False
        assert "not on the Approved Vendor List (AVL)" in result.violation_details

    def test_allowlist_fail_unregistered_supplier(self):
        candidates = [
            {"name": "EuroLogix Components", "is_allowlisted": True}
        ]
        result = DeterministicConstraintEngine.validate_supplier_allowlist(
            proposed_supplier_name="Unknown Stranger Logistics",
            candidate_suppliers=candidates
        )
        assert result.is_passed is False
        assert "not registered in the Supplier Directory" in result.violation_details

    # 5. ZERO-TOLERANCE SCENARIO FEASIBILITY RULE
    def test_scenario_all_passed_is_feasible(self):
        scenario = {
            "scenario_name": "Test Feasible Scenario",
            "proposed_supplier_name": "EuroLogix Components",
            "quantity": 1000,
            "estimated_cost": 30000.0,
            "lead_time_days": 4
        }
        disruption_payload = {
            "required_units": 1000,
            "target_delivery_days": 7,
            "max_approved_budget": 50000.0
        }
        context = {
            "inventory": {"current_stock": 200},
            "candidate_suppliers": [{"name": "EuroLogix Components", "is_allowlisted": True}]
        }
        is_feasible, checks = DeterministicConstraintEngine.validate_scenario(
            scenario, disruption_payload, context
        )
        assert is_feasible is True
        assert len(checks) == 4
        assert all(c["is_passed"] for c in checks)

    def test_scenario_single_failure_marks_infeasible(self):
        """Zero-tolerance rule: ANY single constraint failure marks scenario infeasible."""
        scenario = {
            "scenario_name": "Too Slow Scenario",
            "proposed_supplier_name": "EuroLogix Components",
            "quantity": 1000,
            "estimated_cost": 30000.0,
            "lead_time_days": 10  # Exceeds target of 7 days
        }
        disruption_payload = {
            "required_units": 1000,
            "target_delivery_days": 7,
            "max_approved_budget": 50000.0
        }
        context = {
            "inventory": {"current_stock": 200},
            "candidate_suppliers": [{"name": "EuroLogix Components", "is_allowlisted": True}]
        }
        is_feasible, checks = DeterministicConstraintEngine.validate_scenario(
            scenario, disruption_payload, context
        )
        assert is_feasible is False
        failed_checks = [c for c in checks if not c["is_passed"]]
        assert len(failed_checks) == 1
        assert failed_checks[0]["constraint_type"] == "LEAD_TIME"

    def test_validate_all_partition(self):
        scenarios = [
            {
                "scenario_name": "Option A - Feasible",
                "proposed_supplier_name": "EuroLogix Components",
                "quantity": 1000,
                "estimated_cost": 35000.0,
                "lead_time_days": 5
            },
            {
                "scenario_name": "Option B - Infeasible Cost",
                "proposed_supplier_name": "Pacific Horizon",
                "quantity": 1000,
                "estimated_cost": 85000.0,  # Over budget of 50k
                "lead_time_days": 3
            }
        ]
        disruption_payload = {
            "required_units": 1000,
            "target_delivery_days": 7,
            "max_approved_budget": 50000.0
        }
        context = {
            "inventory": {"current_stock": 100},
            "candidate_suppliers": [
                {"name": "EuroLogix Components", "is_allowlisted": True},
                {"name": "Pacific Horizon", "is_allowlisted": True}
            ]
        }
        result = DeterministicConstraintEngine.validate_all(scenarios, disruption_payload, context)
        assert len(result["feasible_scenarios"]) == 1
        assert len(result["infeasible_scenarios"]) == 1
        assert result["feasible_scenarios"][0]["scenario_name"] == "Option A - Feasible"
        assert result["infeasible_scenarios"][0]["scenario_name"] == "Option B - Infeasible Cost"

    def test_constraint_validation_node_routing(self):
        """Test node behavior when fewer than 2 scenarios pass constraints."""
        state = {
            "disruption_payload": {
                "required_units": 1000,
                "target_delivery_days": 7,
                "max_approved_budget": 50000.0
            },
            "supplier_context": {
                "inventory": {"current_stock": 0},
                "candidate_suppliers": [{"name": "EuroLogix Components", "is_allowlisted": True}]
            },
            "scenarios": [
                # Only 1 feasible scenario
                {
                    "scenario_name": "Option 1",
                    "proposed_supplier_name": "EuroLogix Components",
                    "quantity": 1000,
                    "estimated_cost": 20000.0,
                    "lead_time_days": 4
                },
                # Infeasible scenario (cost)
                {
                    "scenario_name": "Option 2",
                    "proposed_supplier_name": "EuroLogix Components",
                    "quantity": 1000,
                    "estimated_cost": 99000.0,
                    "lead_time_days": 4
                }
            ],
            "retry_count": 0
        }

        updated_state = constraint_validation_node(state)
        # Should attempt regeneration on first failure (retry_count was 0)
        assert updated_state["workflow_status"] == "REGENERATING"
        assert updated_state["retry_count"] == 1

        # Second failure (retry_count == 1) routes to MANUAL_REVIEW
        updated_state = constraint_validation_node(updated_state)
        assert updated_state["workflow_status"] == "MANUAL_REVIEW"
        assert updated_state["manual_review"]["stage"] == "CONSTRAINT_VALIDATION"
