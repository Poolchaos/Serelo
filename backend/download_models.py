# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

#!/usr/bin/env python3
"""
Pre-download ML models during container startup to avoid download delays during generation.

Run this during Docker build or container startup to cache models locally.
"""
import logging
import sys

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def download_sentence_transformer():
    """Download sentence transformer model for quality metrics."""
    try:
        logger.info("Downloading sentence-transformers/all-MiniLM-L6-v2...")
        from sentence_transformers import SentenceTransformer

        # Download and cache the model
        model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("✓ Sentence transformer model downloaded successfully")

        # Test it works
        test_embedding = model.encode(["test"])
        logger.info(f"✓ Model test successful (embedding shape: {test_embedding.shape})")

        return True
    except Exception as e:
        logger.error(f"✗ Failed to download sentence transformer: {e}")
        logger.warning("Application will use fallback quality metrics")
        return False


def main():
    """Download all required models."""
    logger.info("=== Model Download Script ===")
    logger.info("This script pre-downloads ML models to avoid delays during generation")

    success = True

    # Download sentence transformer for quality metrics
    if not download_sentence_transformer():
        success = False

    if success:
        logger.info("=== All models downloaded successfully ===")
        sys.exit(0)
    else:
        logger.warning("=== Some models failed to download, but app will continue with fallbacks ===")
        sys.exit(0)  # Don't fail startup, just warn


if __name__ == "__main__":
    main()
