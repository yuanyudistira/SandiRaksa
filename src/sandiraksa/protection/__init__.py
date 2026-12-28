"""Protection pipeline for sensitive data treatment."""

from sandiraksa.protection.consistency import (
    ConsistencyManager,
    ConsistencyStats,
    ValueTracker,
)
from sandiraksa.protection.tokenizer import (
    CollisionError,
    Tokenizer,
    TokenizerError,
    TokenizerFactory,
    ValueNormalizer,
)
from sandiraksa.protection.pipeline import (
    DocumentHandler,
    PipelineError,
    PipelinePhase,
    PipelineProgress,
    PipelineResult,
    ProtectionPipeline,
    TreatmentPlan,
    create_protection_pipeline,
)
from sandiraksa.protection.rescan import (
    LeakageFinding,
    LeakageSeverity,
    LeakageType,
    RescanEngine,
    RescanResult,
    RescanValidator,
    create_rescan_engine,
    create_validator,
)


def __getattr__(name: str):
    """Lazy import for document protector classes requiring optional dependencies."""
    # Excel protector classes (require openpyxl)
    excel_exports = {
        "ColumnConfig",
        "ExcelProtector",
        "ExcelProtectionProgress",
        "ExcelProtectionResult",
        "generate_output_path",
        "parse_selected_columns",
    }
    if name in excel_exports:
        from sandiraksa.protection import excel_protector

        if name == "ExcelProtectionProgress":
            return excel_protector.ProtectionProgress
        if name == "ExcelProtectionResult":
            return excel_protector.ProtectionResult
        return getattr(excel_protector, name)

    # CSV protector classes (require openpyxl for some functionality)
    csv_exports = {
        "CSVColumnConfig",
        "CSVProtectionProgress",
        "CSVProtectionResult",
        "CSVProtector",
        "get_csv_columns",
        "parse_csv_columns",
    }
    if name in csv_exports:
        from sandiraksa.protection import csv_protector

        return getattr(csv_protector, name)

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    # Tokenizer
    "Tokenizer",
    "TokenizerFactory",
    "TokenizerError",
    "CollisionError",
    "ValueNormalizer",
    # Consistency
    "ConsistencyManager",
    "ConsistencyStats",
    "ValueTracker",
    # Pipeline
    "ProtectionPipeline",
    "TreatmentPlan",
    "PipelinePhase",
    "PipelineProgress",
    "PipelineResult",
    "PipelineError",
    "DocumentHandler",
    "create_protection_pipeline",
    # Rescan
    "RescanEngine",
    "RescanResult",
    "RescanValidator",
    "LeakageFinding",
    "LeakageType",
    "LeakageSeverity",
    "create_rescan_engine",
    "create_validator",
    # Excel Protector (lazy loaded)
    "ColumnConfig",
    "ExcelProtector",
    "ExcelProtectionProgress",
    "ExcelProtectionResult",
    "generate_output_path",
    "parse_selected_columns",
    # CSV Protector (lazy loaded)
    "CSVColumnConfig",
    "CSVProtectionProgress",
    "CSVProtectionResult",
    "CSVProtector",
    "get_csv_columns",
    "parse_csv_columns",
]
