"""Domain errors for out-of-stock alerts."""


class StockItemNotFoundError(Exception):
    """The item does not exist or is inactive."""

    def __init__(self, item_type: str, item_id: int):
        super().__init__(f"No active {item_type} with ID {item_id}.")


class AlreadyOutOfStockError(Exception):
    """The item already has an open alert."""

    def __init__(self, item_type: str, item_id: int):
        super().__init__(
            f"The {item_type} with ID {item_id} is already marked out of stock."
        )


class StockAlertNotFoundError(Exception):
    """No open alert has the given ID."""

    def __init__(self, alert_id: int):
        super().__init__(f"No open stock alert with ID {alert_id}.")


class AlreadyOnOrderError(Exception):
    """The alert's item was already put on order."""

    def __init__(self, alert_id: int):
        super().__init__(f"Stock alert {alert_id} is already on order.")
