# Technical Report: EVSE Hybrid Assistant

## Overview
This document presents the technical implementation of an EVSE (Electric Vehicle Supply Equipment) hybrid assistant that combines local LLM inference with external API calls for optimal performance and accuracy.

## Architecture
The system implements a hybrid approach where:
1. Local LLM handles routine queries efficiently
2. External API is used only when escalation thresholds are met
3. EVSE scoring provides confidence assessment

## Implementation Details
- **Local Model**: M=5 generation with log-probability retrieval
- **EVSE Scoring**: Sanity check values of 1.83 and 2.20
- **Threshold System**: Escalation to API based on confidence thresholds
- **Evaluation**: 50 question triviaQA dataset with AUROC metrics

## Key Components
The system consists of several modules:
- `llm_local.py`: Local LLM generation and log-probability retrieval
- `evse_scoring.py`: EVSE scoring wrapper with sanity checks
- `router.py`: Threshold-based escalation routing
- `llm_api.py`: External API calling interface
- `eval_triviaqa.py`: Evaluation framework for quality assessment
- `app.py`: Streamlit UI integration

## Data Management
All model responses and probabilities are cached in the data/cache/ directory to improve performance.
