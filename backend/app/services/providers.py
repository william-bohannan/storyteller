from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.core.config import settings

ProviderId = Literal["zen", "xai"]
ModelApi = Literal["responses", "chat"]


@dataclass(frozen=True)
class ModelInfo:
    id: str
    name: str
    api: ModelApi = "responses"


@dataclass(frozen=True)
class ProviderSpec:
    id: ProviderId
    name: str
    models: tuple[ModelInfo, ...]
    default_model: str

    @property
    def configured(self) -> bool:
        if self.id == "zen":
            return bool(settings.zen_api_key)
        return bool(settings.xai_api_key)

    @property
    def api_key(self) -> str:
        if self.id == "zen":
            return settings.zen_api_key
        return settings.xai_api_key

    @property
    def base_url(self) -> str:
        if self.id == "zen":
            return settings.zen_base_url
        return settings.xai_base_url

    def model(self, model_id: str) -> ModelInfo | None:
        for item in self.models:
            if item.id == model_id:
                return item
        return None


ZEN_MODELS: tuple[ModelInfo, ...] = (
    ModelInfo("grok-4.6", "Grok 4.6"),
    ModelInfo("grok-4.5", "Grok 4.5"),
    ModelInfo("grok-build-0.1", "Grok Build 0.1"),
    ModelInfo("gpt-5.6-sol", "GPT 5.6 Sol"),
    ModelInfo("gpt-5.6-terra", "GPT 5.6 Terra"),
    ModelInfo("gpt-5.6-luna", "GPT 5.6 Luna"),
    ModelInfo("gpt-5.5", "GPT 5.5"),
    ModelInfo("gpt-5.5-pro", "GPT 5.5 Pro"),
    ModelInfo("gpt-5.4", "GPT 5.4"),
    ModelInfo("gpt-5.4-mini", "GPT 5.4 Mini"),
    ModelInfo("gpt-5.4-nano", "GPT 5.4 Nano"),
    ModelInfo("gpt-5.3-codex", "GPT 5.3 Codex"),
    ModelInfo("muse-spark-1.2", "Muse Spark 1.2"),
    ModelInfo("deepseek-v4-pro", "DeepSeek V4 Pro", "chat"),
    ModelInfo("deepseek-v4-flash", "DeepSeek V4 Flash", "chat"),
    ModelInfo("minimax-m3", "MiniMax M3", "chat"),
    ModelInfo("minimax-m2.7", "MiniMax M2.7", "chat"),
    ModelInfo("glm-5.2", "GLM 5.2", "chat"),
    ModelInfo("glm-5.1", "GLM 5.1", "chat"),
    ModelInfo("kimi-k2.7-code", "Kimi K2.7 Code", "chat"),
    ModelInfo("kimi-k3", "Kimi K3", "chat"),
    ModelInfo("kimi-k2.6", "Kimi K2.6", "chat"),
    ModelInfo("big-pickle", "Big Pickle", "chat"),
    ModelInfo("mimo-v2.5-free", "MiMo-V2.5 Free", "chat"),
    ModelInfo("hy3-free", "Hy3 Free", "chat"),
    ModelInfo("nemotron-3-ultra-free", "Nemotron 3 Ultra Free", "chat"),
    ModelInfo("nemotron-3.5-lightning-free", "Nemotron 3.5 Lightning Free", "chat"),
    ModelInfo("muse-spark-1.2-contributor-free", "Muse Spark 1.2 Contributor Free"),
)

XAI_MODELS: tuple[ModelInfo, ...] = (
    ModelInfo("grok-4.6", "Grok 4.6"),
    ModelInfo("grok-4.5", "Grok 4.5"),
    ModelInfo("grok-4.3", "Grok 4.3"),
    ModelInfo("grok-4.20-0309-reasoning", "Grok 4.20 Reasoning"),
    ModelInfo("grok-4.20-0309-non-reasoning", "Grok 4.20"),
    ModelInfo("grok-build-0.1", "Grok Build 0.1"),
)

PROVIDERS: dict[ProviderId, ProviderSpec] = {
    "zen": ProviderSpec(
        id="zen",
        name="ZEN",
        models=ZEN_MODELS,
        default_model=settings.zen_model or "grok-4.6",
    ),
    "xai": ProviderSpec(
        id="xai",
        name="XAI",
        models=XAI_MODELS,
        default_model=settings.xai_model or "grok-4.6",
    ),
}


def get_provider(provider_id: str) -> ProviderSpec:
    spec = PROVIDERS.get(provider_id)  # type: ignore[arg-type]
    if spec is None:
        raise ValueError(f"Unknown provider: {provider_id}")
    return spec


def default_provider_id() -> ProviderId:
    if PROVIDERS["zen"].configured:
        return "zen"
    return "xai"


def normalize_selection(provider_id: str, model_id: str) -> tuple[ProviderId, str, ModelInfo]:
    spec = get_provider(provider_id)
    model = spec.model(model_id)
    if model is None:
        fallback = spec.model(spec.default_model) or spec.models[0]
        return spec.id, fallback.id, fallback
    return spec.id, model.id, model
