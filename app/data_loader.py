import pandas as pd
from pathlib import Path
from typing import List
from app.models import ReferenceIndicator


class DataLoader:

    def __init__(self, reference_file: str = "synthetic_reference_indicators.csv"):
        self.reference_file = Path(reference_file)
        self.reference_indicators: List[ReferenceIndicator] = []

    async def load_reference_indicators(self) -> List[ReferenceIndicator]:
        df = pd.read_csv(self.reference_file)

        # Clean and validate data
        df = df.fillna("")

        self.reference_indicators = [
            ReferenceIndicator(
                reference_id=int(row["reference_id"]),
                label=str(row["label"]),
                metric=str(row["metric"]),
                type=str(row["type"]),
                unit=str(row["unit"]) if row["unit"] else None,
                definition=str(row["definition"])
            )
            for _, row in df.iterrows()
        ]

        return self.reference_indicators

    def get_max_reference_id(self) -> int:
        if not self.reference_indicators:
            return 0
        return max(ind.reference_id for ind in self.reference_indicators)
