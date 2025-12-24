import asyncio
import sys
import json
from datetime import datetime
from pathlib import Path
from app.data_loader import DataLoader
from app.vector_store import VectorStore
from app.matcher import IndicatorMatcher
from app.external_processor import ExternalReportProcessor
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():

    print("=" * 80)
    print("EXTERNAL INDICATOR MATCHING SCRIPT")
    print("=" * 80)
    print()

    try:
        print("Initializing vector store with Gemini embeddings...")
        vector_store = VectorStore(
            model_name="gemini-embedding-001",
            embedding_dim=1536
        )
        print("vector store initialized\n")

        print("Loading reference indicators...")
        data_loader = DataLoader("synthetic_reference_indicators.csv")
        indicators = await data_loader.load_reference_indicators()
        print(f"Loaded {len(indicators)} reference indicators\n")

        print("Indexing indicators into vector store...")
        await vector_store.index_indicators(indicators)
        print("Indexing complete\n")

        print("Initializing matcher...")
        matcher = IndicatorMatcher(vector_store, data_loader)
        print("Matcher initialized\n")

        print("Initializing external report processor...")
        processor = ExternalReportProcessor(matcher)
        print("Processor initialized\n")

        print("=" * 80)
        print("PROCESSING EXTERNAL REPORT")
        print("=" * 80)
        print()

        results = await processor.process_csv("synthetic_external_report.csv")

        print("\n")
        report = processor.generate_report(results)
        print(report)

        output_json = "external_report_matching_results.json"

        output_data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "source_file": "synthetic_external_report.csv",
                "reference_file": "synthetic_reference_indicators.csv",
                "embedding_model": "gemini-embedding-001",
                "similarity_threshold": 0.75
            },
            "statistics": results["statistics"],
            "results": results["results"]
        }

        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        print()
        print("=" * 80)
        print(f"✓ Results saved to: {output_json}")
        print("=" * 80)

        stats = results["statistics"]
        print("\nSUMMARY:")
        print(f"  Total processed: {stats['total']}")
        print(f"  Matched: {stats['matched']} ({stats['matched']/stats['total']*100:.1f}%)")
        print(f"  New created: {stats['new_created']} ({stats['new_created']/stats['total']*100:.1f}%)")
        print(f"  High confidence: {stats['high_confidence']}")
        print(f"  Medium confidence: {stats['medium_confidence']}")

        return 0

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        print(f"\n ERROR: File not found - {e}")
        print("Make sure synthetic_external_report.csv exists in the current directory.")
        return 1

    except Exception as e:
        logger.error(f"Error processing external report: {e}", exc_info=True)
        print(f"\n ERROR: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
