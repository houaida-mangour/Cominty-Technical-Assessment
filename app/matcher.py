from typing import Optional, Tuple, List, Dict, Any
from app.models import ReferenceIndicator, MatchRequest, MatchResponse
from app.vector_store import VectorStore
from app.data_loader import DataLoader
from difflib import SequenceMatcher


class IndicatorMatcher:

    SIMILARITY_THRESHOLD = 0.75

    def __init__(self, vector_store: VectorStore, data_loader: DataLoader):
        self.vector_store = vector_store
        self.data_loader = data_loader
        self.new_indicators: List[ReferenceIndicator] = []

    async def match(self, request: MatchRequest) -> MatchResponse:
        candidates = await self.vector_store.search_similar(
            query_text=request.label,
            type_filter=request.type,
            top_k=10
        )

        if not candidates:
            filters = []
            if request.type:
                filters.append(f"type '{request.type}'")

            filter_msg = " and ".join(filters) if filters else "no filters"
            return await self._create_new_indicator(
                request, f"No indicators with {filter_msg} found"
            )

        best_match = await self._evaluate_candidates(request, candidates)

        if best_match is None:
            return await self._create_new_indicator(
                request,
                f"No sufficiently similar indicator found (best similarity: {candidates[0]['similarity']:.2f}, threshold: {self.SIMILARITY_THRESHOLD})",
            )

        return MatchResponse(
            matched=True,
            reference_id=best_match["reference_id"],
            confidence=round(best_match["confidence"], 2),
            reasoning=best_match["reasoning"],
        )

    async def _evaluate_candidates(
        self, request: MatchRequest, candidates: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        scored_candidates = []

        for candidate in candidates:
            semantic_score = candidate["similarity"]

            lexical_score = SequenceMatcher(
                None, request.label.lower(), candidate["label"].lower()
            ).ratio()

            unit_boost = 0.0
            if request.unit and candidate["unit"]:
                if request.unit.lower() == candidate["unit"].lower():
                    unit_boost = 0.05

            final_score = 0.80 * semantic_score + 0.15 * lexical_score + unit_boost

            scored_candidates.append(
                {
                    "reference_id": candidate["reference_id"],
                    "label": candidate["label"],
                    "semantic_score": semantic_score,
                    "lexical_score": lexical_score,
                    "unit_boost": unit_boost,
                    "final_score": final_score,
                    "candidate": candidate,
                }
            )

        scored_candidates.sort(key=lambda x: x["final_score"], reverse=True)

        top_candidates = [
            c
            for c in scored_candidates
            if c["final_score"] >= self.SIMILARITY_THRESHOLD
        ]

        if not top_candidates:
            return None

        top_score = top_candidates[0]["final_score"]
        similar_top_candidates = [
            c for c in top_candidates if abs(c["final_score"] - top_score) < 0.02
        ]

        best_match = min(similar_top_candidates, key=lambda x: x["reference_id"])

        reasoning_parts = [
            f"Semantic similarity: {best_match['semantic_score']:.2f}",
            f"Lexical similarity: {best_match['lexical_score']:.2f}",
        ]

        if best_match["unit_boost"] > 0:
            reasoning_parts.append("Unit match")

        if len(similar_top_candidates) > 1:
            reasoning_parts.append(
                f"Selected lowest reference_id among {len(similar_top_candidates)} similar matches"
            )

        reasoning = (
            f"Match found (score: {best_match['final_score']:.2f}). "
            + ", ".join(reasoning_parts)
        )

        return {
            "reference_id": best_match["reference_id"],
            "confidence": best_match["final_score"],
            "reasoning": reasoning,
        }

    async def _create_new_indicator(
        self, request: MatchRequest, reason: str
    ) -> MatchResponse:
 
        max_id = self.data_loader.get_max_reference_id()
        if self.new_indicators:
            max_id = max(max_id, max(ind.reference_id for ind in self.new_indicators))

        new_id = max_id + 1

        new_indicator = ReferenceIndicator(
            reference_id=new_id,
            label=request.label,
            metric=f"new_metric_{new_id}",
            type=request.type,
            unit=request.unit,
            definition=f"Auto-generated from external report: {request.label}",
        )

        self.new_indicators.append(new_indicator)
        await self.vector_store.add_new_indicator(new_indicator)

        return MatchResponse(
            matched=False,
            reference_id=new_id,
            confidence=None,
            reasoning=f"New indicator created. {reason}",
        )
