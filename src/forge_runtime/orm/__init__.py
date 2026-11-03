from forge_runtime.orm.soft_deletes import (
    SoftDeletes,
    install_soft_delete_scope,
    only_trashed,
    with_trashed,
    without_trashed,
)

__all__ = [
    "SoftDeletes",
    "install_soft_delete_scope",
    "only_trashed",
    "with_trashed",
    "without_trashed",
]
