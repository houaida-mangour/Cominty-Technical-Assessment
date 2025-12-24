import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
from app.models import ExternalIndicator, MatchRequest, MatchResponse
from app.matcher import IndicatorMatcher
import logging

logger = logging.getLogger(__name__)


class ExternalReportProcessor:

    def __init__(self, matcher: IndicatorMatcher):
        self.matcher = matcher

    async def process_csv(self, csv_path: str = "synthetic_external_report.csv") -> Dict[str, Any]:

        logger.info(f"Processing external report: {csv_path}")

        df = pd.read_csv(csv_path)
        df = df.fillna("")

        external_indicators: List[ExternalIndicator] = []
        for _, row in df.iterrows():
            indicator = ExternalIndicator(
                label=str(row["label"]),
                type=str(row["type"]),
                unit=str(row["unit"]) if row["unit"] else None,
                context=str(row["context"]) if row["context"] else None
            )
            external_indicators.append(indicator)

        logger.info(f"Loaded {len(external_indicators)} external indicators")

        # Match each indicator
        results = []
        stats = {
            "total": len(external_indicators),
            "matched": 0,
            "new_created": 0,
            "high_confidence": 0,
            "medium_confidence": 0,
        }

        for idx, ext_indicator in enumerate(external_indicators, 1):
            logger.info(f"Processing {idx}/{len(external_indicators)}: {ext_indicator.label}")

            # Convert to MatchRequest
            match_request = MatchRequest(
                label=ext_indicator.label,
                type=ext_indicator.type,
                unit=ext_indicator.unit
            )

            # Perform matching
            match_response = await self.matcher.match(match_request)

            # Update statistics
            if match_response.matched:
                stats["matched"] += 1
                if match_response.confidence and match_response.confidence >= 0.85:
                    stats["high_confidence"] += 1
                elif match_response.confidence and match_response.confidence >= 0.75:
                    stats["medium_confidence"] += 1
            else:
                stats["new_created"] += 1

            result = {
                "index": idx,
                "external_label": ext_indicator.label,
                "external_type": ext_indicator.type,
                "external_unit": ext_indicator.unit,
                "context": ext_indicator.context,
                "matched": match_response.matched,
                "reference_id": match_response.reference_id,
                "confidence": match_response.confidence,
                "reasoning": match_response.reasoning
            }
            results.append(result)

        logger.info(f"Processing complete. Matched: {stats['matched']}, New: {stats['new_created']}")

        return {
            "statistics": stats,
            "results": results
        }

    def generate_report(self, processing_results: Dict[str, Any]) -> str:
        stats = processing_results["statistics"]
        results = processing_results["results"]

        report_lines = [
            "=" * 80,
            "EXTERNAL INDICATOR MATCHING REPORT",
            "=" * 80,
            "",
            "STATISTICS:",
            f"  Total indicators processed: {stats['total']}",
            f"  Successfully matched: {stats['matched']} ({stats['matched']/stats['total']*100:.1f}%)",
            f"  New indicators created: {stats['new_created']} ({stats['new_created']/stats['total']*100:.1f}%)",
            f"  High confidence matches (≥0.85): {stats['high_confidence']}",
            f"  Medium confidence matches (0.75-0.85): {stats['medium_confidence']}",
            "",
            "=" * 80,
            "DETAILED RESULTS:",
            "=" * 80,
            ""
        ]

        for result in results:
            status = "MATCHED" if result["matched"] else "✗ NEW"
            confidence_str = f"{result['confidence']:.2f}" if result['confidence'] else "N/A"

            report_lines.extend([
                f"{result['index']}. {status}",
                f"   External: {result['external_label']}",
                f"   Type: {result['external_type']}, Unit: {result['external_unit'] or 'None'}",
                f"   Reference ID: {result['reference_id']}",
                f"   Confidence: {confidence_str}",
                f"   Reasoning: {result['reasoning']}",
                ""
            ])

        return "\n".join(report_lines)
