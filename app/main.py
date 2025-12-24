from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from app.models import MatchRequest, MatchResponse
from app.data_loader import DataLoader
from app.vector_store import VectorStore
from app.matcher import IndicatorMatcher
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

vector_store: VectorStore = None
matcher: IndicatorMatcher = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for FastAPI app
    Initializes data and vector store on startup
    """
    global vector_store, matcher

    logger.info("Starting application...")

    logger.info("Initializing vector store with Gemini embeddings...")
    vector_store = VectorStore(
        model_name="gemini-embedding-001",
        embedding_dim=1536
    )

    logger.info("Loading reference indicators...")
    data_loader = DataLoader("synthetic_reference_indicators.csv")
    indicators = await data_loader.load_reference_indicators()
    logger.info(f"Loaded {len(indicators)} reference indicators")

    logger.info("Indexing indicators into vector store...")
    await vector_store.index_indicators(indicators)
    logger.info("Indexing complete")

    matcher = IndicatorMatcher(vector_store, data_loader)

    logger.info("Application startup complete")

    yield

    logger.info("Shutting down application...")


app = FastAPI(
    title="Cominty Indicator Matching API",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Cominty Indicator Matching API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "vector_store": "initialized" if vector_store else "not initialized",
        "matcher": "initialized" if matcher else "not initialized"
    }


@app.post("/match", response_model=MatchResponse)
async def match_indicator(request: MatchRequest) -> MatchResponse:
    """
    Match an external indicator against the reference catalog

    This endpoint implements the following matching logic:
    1. Type compatibility (hard constraint) - only matches indicators with the same type
    2. Semantic similarity (soft constraint) - uses embeddings to find similar indicators
    3. Deduplication - selects the indicator with the lowest reference_id if multiple match
    4. No match - creates a new indicator if similarity is below threshold

    Args:
        request: MatchRequest containing label, type, and optional unit

    Returns:
        MatchResponse with match result including:
        - matched: True if a match was found, False if new indicator created
        - reference_id: The matched or newly created reference ID
        - confidence: Similarity score (0-1) if matched, None if new
        - reasoning: Explanation of the matching decision

    Raises:
        HTTPException: If matching fails due to system error
    """
    try:
        if not matcher:
            raise HTTPException(
                status_code=503,
                detail="Matcher not initialized. Please wait for application startup to complete."
            )

        logger.info(f"Processing match request for: {request.label}")
        result = await matcher.match(request)
        logger.info(f"Match result: matched={result.matched}, ref_id={result.reference_id}")

        return result

    except Exception as e:
        logger.error(f"Error during matching: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error during matching: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
