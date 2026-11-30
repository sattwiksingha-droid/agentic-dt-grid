"""Four synthetic consumer status agents."""

from schemas.grid import ConsumerStatus


class ConsumerAgent:
    """Report demand and flexibility for one consumer class."""

    def __init__(
        self, consumer_class: str, demand: list[float], flexibility_pct: float = 5.0
    ) -> None:
        """Initialize one consumer class report."""

        self.consumer_class = consumer_class
        self.demand = list(demand)
        self.flexibility_pct = flexibility_pct

    def report(self) -> ConsumerStatus:
        """Return a typed consumer status contract."""

        return ConsumerStatus(
            consumer_id=f"consumer_{self.consumer_class}",
            consumer_class=self.consumer_class,
            demand_mw=self.demand,
            flexibility_pct=self.flexibility_pct,
        )
