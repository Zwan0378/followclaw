"""
MedGemma model loader.

Loads google/medgemma-4b-it in 4-bit quantization using bitsandbytes.
Keeps VRAM usage to ~3.5GB, well within the RTX 4060's 8GB.
"""

import logging
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

from app.core.config import settings

log = logging.getLogger(__name__)

_tokenizer = None
_model = None


def load_model():
    global _tokenizer, _model

    log.info(f"[Chatbot] Loading {settings.MODEL_NAME} in 4-bit mode...")

    quant_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
    )

    _tokenizer = AutoTokenizer.from_pretrained(
        settings.MODEL_NAME,
        token=settings.HF_TOKEN,
        trust_remote_code=True,
    )

    _model = AutoModelForCausalLM.from_pretrained(
        settings.MODEL_NAME,
        token=settings.HF_TOKEN,
        quantization_config=quant_config,
        device_map="auto",
        torch_dtype=torch.float16,
        trust_remote_code=True,
    )

    _model.eval()
    log.info("[Chatbot] Model loaded and ready ✓")


def get_model():
    return _model


def get_tokenizer():
    return _tokenizer
