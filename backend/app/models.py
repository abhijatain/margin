"""Imports every module's tables, so they're all registered on ``Base.metadata``.

Alembic imports this file to know what the database should look like. When a
module gets a ``models.py``, add one import line here, e.g.::

    from app.modules.tasks import models as tasks_models  # noqa: F401

There are no tables yet; the first ones arrive with data lineage.
"""
