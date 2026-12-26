"""Natural Language Inference (NLI) cross-encoder verifier service."""

import logging
from dataclasses import dataclass
from typing import Any

import torch

logger = logging.getLogger(__name__)

# Trained directly on MNLI + FEVER + ANLI (compact & strong for claim verification!)
DEFAULT_NLI_MODEL = "MoritzLaurer/DeBERTa-v3-small-mnli-fever-docnli-ling-2c"
# Wait: use 3-class MNLI+FEVER+ANLI base model so SUPPORTS / REFUTES / NEI are all native!
RECOMMENDED_NLI_MODEL = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"


@dataclass
class NLIResult:
    """Entailment verdict for a single (evidence, claim) pair."""

    label: str  # SUPPORTS | REFUTES | NOT_ENOUGH_INFO
    confidence: float
    probabilities: dict[str, float]


def _normalize_id2label(raw_label: str) -> str:
    """Map model-specific NLI label strings to VeritasAI canonical labels."""
    upper = raw_label.strip().upper()
    if "ENTAIL" in upper or "SUPPORT" in upper:
        return "SUPPORTS"
    if "CONTRA" in upper or "REFUT" in upper:
        return "REFUTES"
    return "NOT_ENOUGH_INFO"


class NLIVerifierService:
    """Evaluates whether evidence passages entail, contradict, or are neutral to a claim."""

    def __init__(self, model_name: str = RECOMMENDED_NLI_MODEL) -> None:
        self.model_name = model_name
        self._tokenizer: Any = None
        self._model: Any = None
        self._device: str = "cpu"
        self._id2label: dict[int, str] = {}

    def load(self) -> None:
        """Load tokenizer & sequence-classification model once onto MPS or CPU."""
        if self._model is not None:
            return
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        if torch.backends.mps.is_available():
            self._device = "mps"
        elif torch.cuda.is_available():
            self._device = "cuda"
        else:
            self._device = "cpu"

        logger.info("Loading NLI model '%s' on %s...", self.model_name, self._device)
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self._model.to(self._device)
        self._model.eval()

        # Always read label order from model config — never hardcode indices!
        self._id2label = {
            int(idx): _normalize_id2label(str(lbl))
            for idx, lbl in self._model.config.id2label.items()
        }
        logger.info("NLI label mapping loaded: %s", self._id2label)

    def predict_batch(self, premises: list[str], hypothesis: str) -> list[NLIResult]:
        """Run batched NLI inference for multiple evidence passages against one claim."""
        if not premises:
            return []
        self.load()

        # Truncate long abstracts sensibly while keeping the hypothesis intact.
        inputs = self._tokenizer(
            premises,
            [hypothesis] * len(premises),
            padding=True,
            truncation="only_first",
            max_length=512,
            return_tensors="pt",
        )
        inputs = {key: value.to(self._device) for key, value in inputs.items()}

        with torch.no_grad():
            logits = self._model(**inputs).logits
            probs = torch.softmax(logits, dim=-1).detach().cpu().tolist()

        results: list[NLIResult] = []
        for row in probs:
            label_probs: dict[str, float] = {
                "SUPPORTS": 0.0,
                "REFUTES": 0.0,
                "NOT_ENOUGH_INFO": 0.0,
            }
            for idx, prob in enumerate(row):
                canonical = self._id2label.get(idx, "NOT_ENOUGH_INFO")
                label_probs[canonical] += float(prob)

            best_label = max(label_probs, key=lambda key: label_probs[key])
            results.append(
                NLIResult(
                    label=best_label,
                    confidence=round(label_probs[best_label], 4),
                    probabilities={k: round(v, 4) for k, v in label_probs.items()},
                )
            )
        return results
