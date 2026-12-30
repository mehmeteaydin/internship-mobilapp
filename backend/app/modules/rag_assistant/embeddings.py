from __future__ import annotations

import hashlib
import math
import os
import re
from typing import Any, Protocol

import httpx

EMBEDDING_DIMENSIONS = 384

_TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
_TOKEN_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = {
    "ve",
    "veya",
    "ile",
    "icin",
    "bu",
    "bir",
    "mi",
    "mu",
    "miyim",
    "muyum",
    "mı",
    "mü",
    "da",
    "de",
    "ki",
    "ne",
    "kadar",
    "nasil",
    "nelerdir",
    "hangi",
    "gore",
    "olarak",
    "uzere",
    "gibi",
    "daha",
    "sonra",
    "once",
    "icinde",
    "var",
    "yok",
    "olur",
    "midir",
    "mudur",
    "yapabilir",
    "edebilir",
    "gerekiyor",
    "lazim",
    "fazla",
}

# Canonical Turkish internship synonym groups so paraphrased student questions match official FAQ terms
_SYNONYM_GROUPS: tuple[tuple[str, ...], ...] = (
    ("defter", "rapor", "dosya"),
    ("isyeri", "firma", "sirket", "kurum", "isletme"),
    ("uzaktan", "remote", "evden", "online", "hibrit"),
    ("yurtdisi", "yurt", "yurtdışı", "abroad"),
    ("sgk", "sigorta", "prim", "ise", "giris", "bildirge"),
    ("obisis", "obs", "sistem"),
    ("itiraz", "red", "reddedildi", "reddedilen"),
    ("kargo", "posta", "taahhutlu", "sehir", "disi"),
    ("mezun", "bitirmis", "sadece"),
    ("muaf", "muafiyet", "denklik", "saydirma", "intibak"),
    ("sicil", "fisi", "zarf"),
    ("butunleme", "but"),
    ("istege", "bagli", "gonullu", "ek"),
    ("devamsizlik", "devam", "mazeret"),
    ("basvuru", "muracaat", "evrak", "belge"),
    ("muhendis", "danisman", "sorumlu", "yetkili"),
    ("eposta", "mail", "email", "ymstaj"),
    ("harc", "azami", "ogrenim", "suresi"),
    ("cift", "anadal", "yandal", "cap"),
    ("iki", "ikinci", "birden"),
    ("zorunlu", "gerekmektedir", "gereklidir", "gerekiyor", "sart", "sarttir"),
)

_SYNONYM_TO_CANONICAL: dict[str, str] = {}
for _group in _SYNONYM_GROUPS:
    _canon = f"syn_{_group[0]}"
    for _word in _group:
        _SYNONYM_TO_CANONICAL[_word] = _canon
        if len(_word) >= 4:
            _SYNONYM_TO_CANONICAL[_word[:4]] = _canon


def normalize_turkish(text: str) -> str:
    cleaned = re.sub(r"\[MASKED_[A-Z_]+\]", " ", text)
    # Normalize common Turkish phrases before tokenizing
    lowered = cleaned.translate(_TR_MAP).lower()
    lowered = lowered.replace("e posta", "eposta").replace("e-posta", "eposta")
    lowered = lowered.replace("yurt disi", "yurtdisi").replace("yurt disinda", "yurtdisi")
    lowered = lowered.replace("is yeri", "isyeri").replace("is gunu", "isgunu")
    # Students write "İSG"; the official texts spell the course name out.
    lowered = re.sub(r"\bis sagligi(?: ve (?:is )?guvenligi)?\b", "isg", lowered)
    return re.sub(r"['’`\".,;:!?()\[\]{}/\\—\-]+", " ", lowered)


def tokenize_turkish(text: str) -> list[str]:
    norm = normalize_turkish(text)
    return [tok for tok in _TOKEN_RE.findall(norm) if tok not in _STOPWORDS and len(tok) >= 2]


def _stem_token(tok: str) -> str:
    # Keep "muhendislik" (engineering field) distinct from "muhendis"/"muhendisler" (engineer person)
    if tok.startswith(("muhendislik", "muhendislig")):
        return "muhendislik"
    if tok.startswith("muhendis"):
        return "muhendis"
    return tok[:4] if len(tok) >= 4 else tok


def expand_stems_with_synonyms(tokens: list[str]) -> set[str]:
    stems: set[str] = set()
    for tok in tokens:
        stem = _stem_token(tok)
        stems.add(stem)
        if tok in _SYNONYM_TO_CANONICAL:
            stems.add(_SYNONYM_TO_CANONICAL[tok])
        elif stem in _SYNONYM_TO_CANONICAL:
            stems.add(_SYNONYM_TO_CANONICAL[stem])
    return stems


class EmbeddingProvider(Protocol):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class DeterministicSemanticEmbedder:
    """Offline zero-dependency 384-dim Turkish stem + synonym + char-ngram embedder."""

    def __init__(self, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        self.dimensions = dimensions

    def embed_sync(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        tokens = tokenize_turkish(text)
        if not tokens:
            return vec

        features: list[tuple[str, float]] = []
        for tok in tokens:
            stem = _stem_token(tok)
            features.append((f"w:{tok}", 2.2))
            features.append((f"s:{stem}", 2.8))
            if stem in _SYNONYM_TO_CANONICAL:
                features.append((_SYNONYM_TO_CANONICAL[stem], 1.9))
            if tok in _SYNONYM_TO_CANONICAL:
                features.append((_SYNONYM_TO_CANONICAL[tok], 2.0))
            if len(tok) >= 5 and not tok.startswith("muhendis"):
                features.append((f"s5:{tok[:5]}", 1.8))
            padded = f"^{tok}$"
            for i in range(len(padded) - 2):
                features.append((f"g3:{padded[i:i+3]}", 0.25))

        for i in range(len(tokens) - 1):
            features.append((f"bi:{tokens[i][:5]}_{tokens[i+1][:5]}", 2.0))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_sync(t) for t in texts]

    async def embed_query(self, query: str) -> list[float]:
        return self.embed_sync(query)

    async def embed_passages(self, passages: list[str]) -> list[list[float]]:
        return [self.embed_sync(p) for p in passages]


class LocalFastEmbedProvider:
    """Zero-API local neural Turkish/multilingual embedder (384-dim intfloat/multilingual-e5-small)."""

    def __init__(self, model_name: str = "intfloat/multilingual-e5-small") -> None:
        from fastembed import TextEmbedding  # type: ignore[import-not-found]

        self.model_name = model_name
        self.dimensions = EMBEDDING_DIMENSIONS
        self._model = TextEmbedding(model_name=model_name)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, vec)) for vec in self._model.embed(texts)]

    async def embed_query(self, query: str) -> list[float]:
        vecs = list(self._model.embed([f"query: {query}"]))
        return [float(x) for x in vecs[0]]

    async def embed_passages(self, passages: list[str]) -> list[list[float]]:
        prefixed = [f"passage: {p}" for p in passages]
        return [list(map(float, vec)) for vec in self._model.embed(prefixed)]


class HttpZeroRetentionEmbedder:
    """Optional external embedding API client enforcing zero-data-retention headers."""

    def __init__(
        self,
        api_url: str,
        api_key: str,
        model: str = "text-embedding-3-small",
        dimensions: int = EMBEDDING_DIMENSIONS,
    ) -> None:
        self.api_url = api_url
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Data-Retention": "zero",
        }
        payload = {"input": texts, "model": self.model, "dimensions": self.dimensions}
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(self.api_url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return [item["embedding"][: self.dimensions] for item in data["data"]]


def build_default_embedder() -> EmbeddingProvider:
    backend = os.getenv("RAG_EMBEDDER_BACKEND", "").strip().lower()
    if backend == "fastembed":
        return LocalFastEmbedProvider()

    if backend == "auto" or os.getenv("RAG_ENABLE_LOCAL_MODEL", "").strip().lower() == "true":
        try:
            return LocalFastEmbedProvider()
        except ImportError:
            pass

    api_url = os.getenv("RAG_EMBEDDING_API_URL", "").strip()
    api_key = os.getenv("RAG_EMBEDDING_API_KEY", "").strip()
    if api_url and api_key and backend != "deterministic":
        return HttpZeroRetentionEmbedder(api_url=api_url, api_key=api_key)

    return DeterministicSemanticEmbedder()


def describe_embedder(embedder: EmbeddingProvider) -> dict[str, Any]:
    """Return backend/model/dimension metadata and fingerprint for reindex drift checks."""
    if isinstance(embedder, DeterministicSemanticEmbedder):
        backend = "deterministic"
        model = "turkish-stem-synonym-blake2b-v2"
        dimensions = int(embedder.dimensions)
    elif isinstance(embedder, LocalFastEmbedProvider):
        backend = "fastembed"
        model = str(getattr(embedder, "model_name", "intfloat/multilingual-e5-small"))
        dimensions = int(getattr(embedder, "dimensions", EMBEDDING_DIMENSIONS))
    elif isinstance(embedder, HttpZeroRetentionEmbedder):
        backend = "http"
        model = str(embedder.model)
        dimensions = int(embedder.dimensions)
    else:
        backend = embedder.__class__.__name__.lower()
        model = str(getattr(embedder, "model_name", getattr(embedder, "model", "custom")))
        dimensions = int(getattr(embedder, "dimensions", EMBEDDING_DIMENSIONS))
    return {
        "backend": backend,
        "model": model,
        "dimensions": dimensions,
        "fingerprint": f"{backend}:{model}:{dimensions}",
    }


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)
