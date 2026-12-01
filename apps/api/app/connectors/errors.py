class ConnectorUnavailable(ValueError):
    """The connector is not configured; raised when an action is proposed, so the owner is
    told at once instead of approving something that cannot run."""
