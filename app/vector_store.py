import os
from typing import List, Dict, Any, Optional
from supabase import create_client, Client
from app.models import ReferenceIndicator
import logging
import numpy as np
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages embeddings and vector similarity search using Supabase pgvector and Gemini embeddings"""

    def __init__(
        self,
        model_name: str = "gemini-embedding-001",
        embedding_dim: int = 1536,
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
    ):

        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError(
                "Gemini API key not provided. Set GEMINI_API_KEY environment variable."
            )

        self.genai_client = genai.Client(api_key=self.gemini_api_key)
        self.model_name = model_name
        self.embedding_dim = embedding_dim

        self.supabase_url = supabase_url or os.getenv("SUPABASE_URL")
        self.supabase_key = supabase_key or os.getenv("SUPABASE_KEY")

        if not self.supabase_url or not self.supabase_key:
            raise ValueError(
                "Supabase credentials not provided. "
                "Set SUPABASE_URL and SUPABASE_KEY environment variables."
            )

        self.supabase: Client = create_client(self.supabase_url, self.supabase_key)

        self.table_name = "reference_indicators"

        logger.info(
            f"Initialized VectorStore with Gemini {model_name} (dim: {self.embedding_dim})"
        )

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using Gemini"""
        result = self.genai_client.models.embed_content(
            model=self.model_name,
            contents=text,
            config=types.EmbedContentConfig(output_dimensionality=self.embedding_dim),
        )
        return result.embeddings[0].values

    async def _ensure_table_exists(self):

        try:
            # Check if table exists by trying to query it
            result = self.supabase.table(self.table_name).select("*").limit(1).execute()
            logger.info(f"Table {self.table_name} exists")
        except Exception as e:
            logger.warning(f"Table might not exist: {e}")

    async def index_indicators(self, indicators: List[ReferenceIndicator]):

        await self._ensure_table_exists()

        try:
            self.supabase.table(self.table_name).delete().neq(
                "reference_id", -1
            ).execute()
            logger.info("Cleared existing indicators")
        except Exception as e:
            logger.warning(f"Could not clear existing data: {e}")

        # Prepare batch insert
        records = []
        for indicator in indicators:
            text = f"{indicator.label}. {indicator.definition}"
            embedding = self.generate_embedding(text)

            record = {
                "reference_id": indicator.reference_id,
                "label": indicator.label,
                "metric": indicator.metric,
                "type": indicator.type,
                "unit": indicator.unit or "",
                "definition": indicator.definition,
                "embedding": embedding,
                "combined_text": text,
            }
            records.append(record)

        # Batch insert (Supabase handles batches well)
        batch_size = 50
        for i in range(0, len(records), batch_size):
            batch = records[i : i + batch_size]
            try:
                self.supabase.table(self.table_name).insert(batch).execute()
                logger.info(
                    f"Inserted batch {i//batch_size + 1} ({len(batch)} records)"
                )
            except Exception as e:
                logger.error(f"Error inserting batch: {e}")
                raise

        logger.info(f"Successfully indexed {len(indicators)} indicators")

    async def search_similar(
        self,
        query_text: str,
        unit_filter: Optional[str] = None,
        type_filter: Optional[str] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:

        # Generate query embedding
        query_embedding = self.generate_embedding(query_text)

        try:
            # Call the RPC function for vector similarity search
            params = {
                "query_embedding": query_embedding,
                "match_threshold": 0.0,
                "match_count": top_k,
            }

            if unit_filter:
                params["unit_filter"] = unit_filter

            if type_filter:
                params["type_filter"] = type_filter

            # Use the match_indicators RPC function
            result = self.supabase.rpc("match_indicators", params).execute()

            matches = []
            if result.data:
                for row in result.data:
                    matches.append(
                        {
                            "reference_id": row.get("reference_id"),
                            "label": row.get("label"),
                            "metric": row.get("metric"),
                            "type": row.get("type"),
                            "unit": row.get("unit", ""),
                            "definition": row.get("definition"),
                            "similarity": float(row.get("similarity", 0)),
                            "document": row.get("combined_text", ""),
                        }
                    )

            return matches

        except Exception as e:
            logger.error(f"Error in vector search: {e}")

            return await self._fallback_search(
                query_text, unit_filter, type_filter, top_k
            )

    async def add_new_indicator(self, indicator: ReferenceIndicator):
        """
        Add a new indicator to Supabase

        Args:
            indicator: The new indicator to add
        """
        text = f"{indicator.label}. {indicator.definition}"
        embedding = self.generate_embedding(text)

        record = {
            "reference_id": indicator.reference_id,
            "label": indicator.label,
            "metric": indicator.metric,
            "type": indicator.type,
            "unit": indicator.unit or "",
            "definition": indicator.definition,
            "embedding": embedding,
            "combined_text": text,
        }

        try:
            self.supabase.table(self.table_name).insert(record).execute()
            logger.info(
                f"Added new indicator with reference_id: {indicator.reference_id}"
            )
        except Exception as e:
            logger.error(f"Error adding new indicator: {e}")
            raise
