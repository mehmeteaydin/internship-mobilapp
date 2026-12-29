from __future__ import annotations

import asyncio
import html as html_lib
import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx
from fastapi import HTTPException, status
from lxml import html as lxml_html

from app.core.errors import ApiError
from app.modules.rag_assistant.chunking import compute_sha256

ALLOWED_SYNC_HOSTS = frozenset({"ym.erciyes.edu.tr"})
MAX_SYNC_REDIRECTS = 5
_REDIRECT_STATUS_CODES = frozenset({301, 302, 303, 307, 308})

ERCIYES_SSS_URL = "https://ym.erciyes.edu.tr/tr/staj-sss"
ERCIYES_ILKELERI_URL = "https://ym.erciyes.edu.tr/tr/staj-ilkeleri"


@dataclass(frozen=True)
class OfficialPreset:
    key: str
    url: str
    source_id: str
    source_title: str
    source_type: str
    priority: int


ERCIYES_PRESETS: dict[str, OfficialPreset] = {
    "staj_sss": OfficialPreset(
        key="staj_sss",
        url=ERCIYES_SSS_URL,
        source_id="src-erciyes-ym-sss",
        source_title="Erciyes Üniversitesi Yazılım Mühendisliği Staj SSS",
        source_type="FAQ",
        priority=3,
    ),
    "staj_ilkeleri": OfficialPreset(
        key="staj_ilkeleri",
        url=ERCIYES_ILKELERI_URL,
        source_id="src-erciyes-ym-ilkeleri",
        source_title="Erciyes Üniversitesi Yazılım Mühendisliği Staj Uygulama İlkeleri",
        source_type="COMMITTEE_RULE",
        priority=2,
    ),
}


@dataclass(frozen=True)
class FaqEntry:
    number: int
    question: str
    answer: str


@dataclass(frozen=True)
class ParsedOfficialPage:
    markdown: str
    content_hash: str
    item_count: int


_SSS_QUESTION_RE = re.compile(r"^(\d{1,3})\)\s*(.+)$")
_ILKE_HEADING_RE = re.compile(r"^(\d{1,2})\.\s+([A-ZÇĞİÖŞÜ0-9\s,/\-’'()]{4,})$")


def is_disallowed_ip(ip_str: str) -> bool:
    addr = ipaddress.ip_address(ip_str)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
        or not addr.is_global
    )


async def _resolve_host_ips(hostname: str, port: int) -> list[str]:
    infos = await asyncio.to_thread(socket.getaddrinfo, hostname, port, 0, socket.SOCK_STREAM)
    ips: list[str] = []
    for info in infos:
        ip_str = str(info[4][0])
        if ip_str not in ips:
            ips.append(ip_str)
    return ips


async def _validate_host_ips(hostname: str, port: int) -> None:
    try:
        ips = await _resolve_host_ips(hostname, port)
    except OSError as exc:
        raise ApiError(
            status_code=502,
            code="RAG_SYNC_UPSTREAM_UNAVAILABLE",
            message="Resmî Erciyes sayfasının alan adı çözümlenemedi.",
        ) from exc
    if not ips:
        raise ApiError(
            status_code=502,
            code="RAG_SYNC_UPSTREAM_UNAVAILABLE",
            message="Resmî Erciyes sayfasının alan adı çözümlenemedi.",
        )
    for ip_str in ips:
        if is_disallowed_ip(ip_str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "RAG_SYNC_PRIVATE_IP_NOT_ALLOWED",
                    "message": "Özel veya yerel IP adreslerine erişim güvenlik politikası gereği reddedildi.",
                },
            )


def validate_allowed_sync_url(raw_url: str, *, error_code: str = "RAG_SYNC_URL_NOT_ALLOWED") -> str:
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme.lower() != "https"
        or parsed.username
        or parsed.password
        or host not in ALLOWED_SYNC_HOSTS
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": error_code,
                "message": (
                    "Yalnızca izin verilen resmî Erciyes Yazılım Mühendisliği URL'lerinden "
                    "(https://ym.erciyes.edu.tr) senkronizasyon yapılabilir."
                ),
            },
        )
    return cleaned


def _extract_content_lines(raw_html: str) -> list[str]:
    doc = lxml_html.fromstring(raw_html)
    for bad in doc.xpath(".//script | .//style | .//noscript"):
        bad.drop_tree()

    container_nodes = doc.xpath("//*[@id='content-size']")
    container = container_nodes[0] if container_nodes else doc
    fragment = lxml_html.tostring(container, encoding="unicode")

    # Convert block breaks to newlines before stripping tags so paragraphs remain separated
    fragment = re.sub(r"</?(?:text|span)[^>]*>", "", fragment, flags=re.IGNORECASE)
    fragment = re.sub(r"<(?:br|p|div|li|tr|h[1-6])[^>]*>", "\n", fragment, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", fragment)
    text = html_lib.unescape(text)

    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return [line for line in lines if line]


def parse_erciyes_sss_html(
    raw_html: str,
    *,
    source_url: str = ERCIYES_SSS_URL,
) -> ParsedOfficialPage:
    """Parses numbered FAQ Q&A entries from ym.erciyes.edu.tr/tr/staj-sss into article Markdown."""
    lines = _extract_content_lines(raw_html)
    entries: list[FaqEntry] = []
    current_num: int | None = None
    current_q = ""
    answer_lines: list[str] = []

    for line in lines:
        match = _SSS_QUESTION_RE.match(line)
        if match:
            if current_num is not None:
                entries.append(
                    FaqEntry(
                        number=current_num,
                        question=current_q,
                        answer="\n".join(answer_lines).strip(),
                    )
                )
            current_num = int(match.group(1))
            current_q = match.group(2).strip()
            answer_lines = []
        elif current_num is not None:
            # Stop if footer boilerplate leaks in
            if line.startswith("Erciyes Üniversitesi, Mühendislik Fakültesi"):
                break
            answer_lines.append(line)

    if current_num is not None:
        entries.append(
            FaqEntry(
                number=current_num,
                question=current_q,
                answer="\n".join(answer_lines).strip(),
            )
        )

    if not entries:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "RAG_SYNC_PARSE_EMPTY",
                "message": "SSS sayfasından numaralı soru-cevap kaydı çıkarılamadı.",
            },
        )

    md_parts = [
        "# Erciyes Üniversitesi Yazılım Mühendisliği — Staj Sıkça Sorulan Sorular (SSS)",
        "",
        "**Kaynak Belge:** Erciyes Üniversitesi Yazılım Mühendisliği Staj SSS",
        f"**Resmî URL:** {source_url}",
        "",
        "---",
        "",
    ]
    for entry in entries:
        code = f"SSS-{entry.number:02d}"
        md_parts.append(f"## {code} — {entry.question}")
        md_parts.append(entry.answer)
        md_parts.append("")

    markdown = "\n".join(md_parts).strip() + "\n"
    return ParsedOfficialPage(
        markdown=markdown,
        content_hash=compute_sha256(markdown),
        item_count=len(entries),
    )


def _is_uppercase_section_heading(line: str) -> tuple[int, str] | None:
    match = _ILKE_HEADING_RE.match(line)
    if not match:
        return None
    title = match.group(2).strip()
    if any(ch.islower() for ch in title):
        return None
    return int(match.group(1)), title


def parse_erciyes_staj_ilkeleri_html(
    raw_html: str,
    *,
    source_url: str = ERCIYES_ILKELERI_URL,
) -> ParsedOfficialPage:
    """Parses numbered Staj Uygulama İlkeleri sections from ym.erciyes.edu.tr/tr/staj-ilkeleri."""
    lines = _extract_content_lines(raw_html)
    sections: list[tuple[str, str, list[str]]] = []
    intro_lines: list[str] = []
    current_code: str | None = None
    current_title = ""
    current_body: list[str] = []

    for line in lines:
        if line in {"ERCİYES ÜNİVERSİTESİ", "MÜHENDİSLİK FAKÜLTESİ", "YAZILIM MÜHENDİSLİĞİ BÖLÜMÜ", "STAJ UYGULAMA İLKELERİ"}:
            continue
        if line.startswith("Erciyes Üniversitesi, Mühendislik Fakültesi"):
            break

        heading = _is_uppercase_section_heading(line)
        if heading:
            if current_code is not None:
                sections.append((current_code, current_title, current_body))
            sec_num, sec_title = heading
            current_code = f"İlke {sec_num}"
            current_title = sec_title
            current_body = []
        elif current_code is None:
            intro_lines.append(line)
        else:
            current_body.append(line)

    if current_code is not None:
        sections.append((current_code, current_title, current_body))

    if not sections:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "RAG_SYNC_PARSE_EMPTY",
                "message": "Staj Uygulama İlkeleri sayfasından bölüm çıkarılamadı.",
            },
        )

    md_parts = [
        "# Erciyes Üniversitesi Yazılım Mühendisliği Bölümü — Staj Uygulama İlkeleri",
        "",
        "**Kaynak Belge:** Erciyes Üniversitesi Yazılım Mühendisliği Staj Uygulama İlkeleri",
        f"**Resmî URL:** {source_url}",
        "",
        "---",
        "",
    ]
    if intro_lines:
        md_parts.append("## İlke 0 — Genel Esaslar")
        md_parts.extend(intro_lines)
        md_parts.append("")

    for code, title, body in sections:
        md_parts.append(f"## {code} — {title}")
        md_parts.extend(body)
        md_parts.append("")

    markdown = "\n".join(md_parts).strip() + "\n"
    total_sections = len(sections) + (1 if intro_lines else 0)
    return ParsedOfficialPage(
        markdown=markdown,
        content_hash=compute_sha256(markdown),
        item_count=total_sections,
    )


async def fetch_official_html(url: str) -> str:
    current_url = validate_allowed_sync_url(url)
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
            for hop in range(MAX_SYNC_REDIRECTS + 1):
                parsed = urlparse(current_url)
                hostname = (parsed.hostname or "").lower()
                await _validate_host_ips(hostname, parsed.port or 443)

                resp = await client.get(
                    current_url,
                    headers={"User-Agent": "StajYardimcisi-OfficialSync/3.1"},
                )
                if resp.status_code in _REDIRECT_STATUS_CODES:
                    if hop >= MAX_SYNC_REDIRECTS:
                        raise ApiError(
                            status_code=502,
                            code="RAG_SYNC_TOO_MANY_REDIRECTS",
                            message="Çok fazla yönlendirme nedeniyle kaynak alınamadı.",
                        )
                    location = (resp.headers.get("location") or "").strip()
                    if not location:
                        raise ApiError(
                            status_code=502,
                            code="RAG_SYNC_UPSTREAM_ERROR",
                            message="Yönlendirme hedefi eksik.",
                        )
                    next_url = urljoin(current_url, location)
                    current_url = validate_allowed_sync_url(
                        next_url,
                        error_code="RAG_SYNC_REDIRECT_NOT_ALLOWED",
                    )
                    continue

                resp.raise_for_status()
                return resp.text
    except httpx.TimeoutException as exc:
        raise ApiError(
            status_code=504,
            code="RAG_SYNC_UPSTREAM_TIMEOUT",
            message="Resmî Erciyes sayfasına erişim zaman aşımına uğradı.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise ApiError(
            status_code=502,
            code="RAG_SYNC_UPSTREAM_ERROR",
            message=f"Resmî kaynak sayfası hata döndürdü (HTTP {exc.response.status_code}).",
            details={"upstream_status": exc.response.status_code},
        ) from exc
    except httpx.HTTPError as exc:
        raise ApiError(
            status_code=502,
            code="RAG_SYNC_UPSTREAM_UNAVAILABLE",
            message="Resmî Erciyes sayfasına şu anda ulaşılamıyor.",
        ) from exc

    raise ApiError(
        status_code=502,
        code="RAG_SYNC_TOO_MANY_REDIRECTS",
        message="Çok fazla yönlendirme nedeniyle kaynak alınamadı.",
    )
