"""Plain-English explanation for stored decisions."""

import sqlite3


class ExplainerAgent:
    """Retrieve or build an operator-readable decision explanation."""

    def explain(self, decision_id: str, connection: sqlite3.Connection) -> str:
        """Return the stored explanation for a decision, or a safe fallback."""

        row = connection.execute(
            "SELECT explanation FROM explanations WHERE decision_id = ?",
            (decision_id,),
        ).fetchone()
        if row:
            return str(row["explanation"])
        return "No stored explanation exists for this decision."
