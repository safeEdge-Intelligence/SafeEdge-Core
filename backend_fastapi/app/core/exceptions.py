class IntegrityConflictError(Exception):
    """A write violated a DB constraint (duplicate id or a bad foreign-key reference).

    Raised by the repository layer, which is the only layer that sees the
    raw SQLAlchemy/asyncpg error; routes catch this and translate it to a
    409 Conflict without leaking driver-level detail to API callers.
    """
