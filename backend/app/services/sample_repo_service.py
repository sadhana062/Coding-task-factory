from pathlib import Path
from git import Repo
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import ActivityLog, Repository
from app.services.repository_analyzer import analyze_repository


SAMPLE_FILES = {
    "pyproject.toml": """[project]
name = "sample-inventory-service"
version = "0.4.2"
description = "Sample Python inventory and order calculation service (demonstration repository)"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.110.0",
    "pydantic>=2.6.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
""",
    "requirements.txt": """fastapi==0.115.6
pydantic==2.10.4
pytest==8.3.4
""",
    "README.md": """# Sample Inventory Service (Demonstration Repository)

> **Note:** This is a built-in **sample repository** created for demonstration when no external repository is supplied.

## Features
- SKU inventory management
- Order total & discount calculation
- Stock reservation checks
""",
    "inventory/__init__.py": """from .service import InventoryService, calculate_order_total

__all__ = ["InventoryService", "calculate_order_total"]
""",
    "inventory/service.py": """from dataclasses import dataclass
from typing import Dict, List


@dataclass
class InventoryItem:
    sku: str
    name: str
    quantity: int
    unit_price: float


class InventoryService:
    \"\"\"In-memory inventory catalog supporting stock tracking and reservations.\"\"\"

    def __init__(self) -> None:
        self._items: Dict[str, InventoryItem] = {}

    def add_item(self, sku: str, name: str, quantity: int, unit_price: float) -> InventoryItem:
        if not sku or not sku.strip():
            raise ValueError("SKU must not be empty.")
        if quantity < 0:
            raise ValueError("Quantity cannot be negative.")
        if unit_price < 0:
            raise ValueError("Unit price cannot be negative.")
        item = InventoryItem(sku=sku.strip(), name=name.strip(), quantity=quantity, unit_price=unit_price)
        self._items[item.sku] = item
        return item

    def get_item(self, sku: str) -> InventoryItem:
        if sku not in self._items:
            raise KeyError(f"Unknown SKU: {sku}")
        return self._items[sku]

    def reserve_stock(self, sku: str, amount: int) -> int:
        if amount <= 0:
            raise ValueError("Reservation amount must be positive.")
        item = self.get_item(sku)
        if item.quantity < amount:
            raise ValueError(f"Insufficient stock for {sku}.")
        item.quantity -= amount
        return item.quantity

    def list_low_stock(self, threshold: int = 5) -> List[InventoryItem]:
        return [item for item in self._items.values() if item.quantity <= threshold]


def calculate_order_total(line_items: List[Dict[str, float]], discount_percent: float = 0.0) -> float:
    \"\"\"Calculate total order cost with optional percentage discount.\"\"\"
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("Discount must be between 0 and 100.")
    subtotal = 0.0
    for entry in line_items:
        qty = entry.get("quantity", 0)
        price = entry.get("unit_price", 0.0)
        if qty < 0 or price < 0:
            raise ValueError("Line item quantity and unit_price must be non-negative.")
        subtotal += qty * price
    return round(subtotal * (1 - discount_percent / 100.0), 2)
""",
    "tests/test_inventory_service.py": """import pytest
from inventory.service import InventoryService, calculate_order_total


def test_add_and_reserve_stock():
    svc = InventoryService()
    svc.add_item("SKU-101", "Mechanical Keyboard", 10, 89.5)
    remaining = svc.reserve_stock("SKU-101", 4)
    assert remaining == 6
    assert svc.get_item("SKU-101").quantity == 6


def test_insufficient_stock_raises():
    svc = InventoryService()
    svc.add_item("SKU-202", "USB-C Hub", 2, 35.0)
    with pytest.raises(ValueError, match="Insufficient stock"):
        svc.reserve_stock("SKU-202", 5)


def test_calculate_order_total_with_discount():
    total = calculate_order_total(
        [{"quantity": 2, "unit_price": 50.0}, {"quantity": 1, "unit_price": 20.0}],
        discount_percent=10.0,
    )
    assert total == 108.0
""",
}


def ensure_sample_repository(db: Session) -> Repository:
    """Create and register the built-in sample demonstration repository if not already present."""
    existing = db.query(Repository).filter(Repository.is_sample == True).first()  # noqa: E712
    settings = get_settings()
    sample_dir = settings.sample_repo_dir / "sample-inventory-service"

    if not sample_dir.exists() or not (sample_dir / "inventory" / "service.py").exists():
        sample_dir.mkdir(parents=True, exist_ok=True)
        for rel_path, content in SAMPLE_FILES.items():
            target = sample_dir / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

        # Initialize real git repository with initial commit so commit hash & branch exist
        if not (sample_dir / ".git").exists():
            git_repo = Repo.init(str(sample_dir))
            with git_repo.config_writer() as cw:
                cw.set_value("user", "name", "Coding Task Factory")
                cw.set_value("user", "email", "ctf@example.local")
            git_repo.index.add(list(SAMPLE_FILES.keys()))
            git_repo.index.commit("Initial sample inventory service v0.4.2")

    if existing:
        return existing

    analysis = analyze_repository(sample_dir)
    repo = Repository(
        name="sample-inventory-service (Sample)",
        source_type="sample",
        source_location="builtin://sample_repo/sample-inventory-service",
        local_path=str(sample_dir),
        language=analysis["primary_language"],
        framework=analysis["framework"],
        dependencies=analysis["dependencies"],
        package_manager=analysis["package_manager"],
        build_command=analysis["build_command"],
        test_command=analysis["test_command"],
        current_branch=analysis["current_branch"],
        starting_commit=analysis["starting_commit"],
        repository_version=analysis["repository_version"],
        analysis_status="analyzed",
        analysis_data=analysis,
        is_sample=True,
    )
    db.add(repo)
    db.flush()
    db.add(
        ActivityLog(
            event_type="repo_analyze",
            entity_id=repo.id,
            title=f"Initialized sample repository: {repo.name}",
            details=f"Language: {repo.language} | Commit: {(repo.starting_commit or '')[:8]}",
            status="success",
        )
    )
    db.commit()
    db.refresh(repo)
    return repo
