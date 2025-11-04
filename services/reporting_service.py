# services/reporting_service.py
import logging
import datetime
from typing import Dict, Any
import json
import os

logger = logging.getLogger(__name__)

class ReportingService:
    """
    Handles generation and storage of usage, retrieval, and summarization reports.
    """

    def __init__(self, report_dir: str = "reports/"):
        self.report_dir = report_dir
        os.makedirs(report_dir, exist_ok=True)
        logger.info(f"ReportingService initialized with directory: {report_dir}")

    def generate_report(self, user_query: str, retrieved_docs: list, summary: str) -> Dict[str, Any]:
        """
        Generates a structured report for each query interaction.
        """
        try:
            report = {
                "timestamp": datetime.datetime.now().isoformat(),
                "query": user_query,
                "retrieved_docs_count": len(retrieved_docs),
                "summary_length": len(summary.split()),
                "summary": summary,
                "metadata": [doc.get("metadata", {}) for doc in retrieved_docs]
            }

            report_name = f"report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            report_path = os.path.join(self.report_dir, report_name)

            with open(report_path, "w") as f:
                json.dump(report, f, indent=4)

            logger.info(f"Report generated: {report_path}")
            return report
        except Exception as e:
            logger.error(f"Failed to generate report: {str(e)}")
            raise e
