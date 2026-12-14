"""Stages 5 + 6: map the raw Moodle model onto the CIM and detect unsupported content.

Principles: order follows the Moodle sections and their ``sequence``; titles come from the source
(a missing title becomes a derived identifier and is reported); nothing is invented; anything that
cannot be represented becomes an ``Unsupported`` entry *and* an item record, never a silent drop and
never a learner-visible placeholder lesson.
"""

import hashlib
import re
from dataclasses import dataclass, field

from .cim import CimCourse, CimFile, CimLesson, CimModule, CimResource, CimSection, ItemRecord, Rights, Unsupported
from .errors import ConversionRefused
from .htmlmd import PH_CLOSE, PH_OPEN, escape_text, html_to_markdown, plain_to_markdown, to_plain
from .limits import Limits
from .media import classify, clean_url, host_of, video_reference
from .moodle import CONTENT_MODULES, Activity, FileRec, MoodleBackup, Section
from .privacy import POLICIES, POLICY_VERSION, scan_emails, scan_identifiers
from .xmlsafe import integer, text

_PRIVATE = re.compile("[]")
_WS = re.compile(r"\s+")
_CODE = re.compile(r"^[A-Z0-9][A-Z0-9-]{0,49}$")
_HASH = re.compile(r"^[0-9a-f]{40}$")
_PROVIDER_LABELS = {"youtube": "YouTube", "vimeo": "Vimeo"}

_ACTION_ASSESSMENT = (
    "Recreate the assessment in LMS-AH when an assessment feature exists, or record the exclusion. "
    "Questions, answers and feedback were not read."
)
UNSUPPORTED_MODULES: dict[str, tuple[str, str, str]] = {
    "quiz": ("ASSESSMENT_NOT_SUPPORTED", "warning", _ACTION_ASSESSMENT),
    "qbank": ("ASSESSMENT_NOT_SUPPORTED", "warning", _ACTION_ASSESSMENT),
    "scorm": ("PACKAGED_RUNTIME", "warning", "Provide the content in another form (pages, PDF) or record the exclusion."),
    "h5pactivity": ("PACKAGED_RUNTIME", "warning", "Provide the content in another form (pages, PDF) or record the exclusion."),
    "imscp": ("PACKAGED_RUNTIME", "warning", "Provide the content in another form (pages, PDF) or record the exclusion."),
    "lti": ("REMOTE_TOOL", "warning", "Remote tools are not converted; link to the tool from a page if licensed, or record the exclusion."),
    "bigbluebuttonbn": ("REMOTE_TOOL", "info", "Live sessions are not converted; record the exclusion."),
    "lesson": ("ACTIVITY_NOT_SUPPORTED_YET", "warning", "Moodle lesson branching is not converted; rewrite as pages or record the exclusion."),
    "subsection": ("DELEGATED_SECTION", "warning", "Flatten the subsection in Moodle and re-export, or record the exclusion."),
}
for _name in ("forum", "chat", "choice", "feedback", "survey", "wiki", "data", "workshop", "glossary"):
    UNSUPPORTED_MODULES[_name] = (
        "COLLABORATIVE_ACTIVITY",
        "info",
        "Collaborative and user-contributed activities are not converted; record the exclusion.",
    )
_UNKNOWN = ("UNKNOWN_ACTIVITY", "warning", "Unsupported plugin: review it in the source and record a decision.")
_MEDIA_ACTIONS = {
    "MEDIA_MISSING": ("error", "The file is referenced but its bytes are not in the backup; re-export or replace it."),
    "MEDIA_INTEGRITY_FAILED": ("error", "The file does not match its recorded checksum or size; re-export the backup."),
    "MEDIA_TOO_LARGE": ("warning", "Host the file elsewhere and add an https link, or reduce its size."),
    "MEDIA_TYPE_MISMATCH": ("error", "The file content does not match its extension; inspect and replace it."),
    "FILE_TYPE_NOT_ALLOWED": ("warning", "The file type is not allowed in LMS-AH packages; convert it (e.g. to PDF) or record the exclusion."),
    "NESTED_ARCHIVE": ("warning", "Archives are never unpacked; provide the contained files individually or record the exclusion."),
    "RESOURCE_LIMIT": ("warning", "A lesson can hold at most 20 resources; split the source page."),
    "FILE_LINK_NOT_CONVERTED": ("warning", "File links inside Markdown text are not converted; attach the file to the item or record the exclusion."),
    "RESOURCE_EXTRA_FILES": ("info", "Only the main file of a resource is converted; add the other files separately if needed."),
}
# Reasons that mean learner content of an item did not reach the package. When an item produced lessons and
# any of these happened while it was converted, the item is "partial", never "converted".
_LOSS_REASONS = frozenset({
    "MEDIA_MISSING", "MEDIA_INTEGRITY_FAILED", "MEDIA_TOO_LARGE", "MEDIA_TYPE_MISMATCH", "FILE_TYPE_NOT_ALLOWED",
    "NESTED_ARCHIVE", "RESOURCE_LIMIT", "FILE_LINK_NOT_CONVERTED", "RESOURCE_EXTRA_FILES", "CONTENT_TOO_LARGE",
    "INSECURE_LINK", "INVALID_URL", "UNSUPPORTED_SCHEME", "URL_CREDENTIAL_REMOVED",
    "COMPLETION_RULE_NOT_CARRIED", "ACCESS_RESTRICTION_NOT_CARRIED",
})
# HTML converter warnings that mean something a learner could see was dropped (scripts/styles are not content;
# mailto links are removed on purpose for privacy and are not a loss).
_LOSS_WARNINGS = frozenset({
    "IMAGE_DATA_URI_DROPPED", "IMAGE_REMOVED", "INTERNAL_LINK_REMOVED", "UNSAFE_LINK_REMOVED", "EMBED_WITHOUT_SOURCE",
    "HTML_TRUNCATED", "FORM_REMOVED", "INVALID_URL", "UNSUPPORTED_SCHEME", "URL_CREDENTIAL_REMOVED",
})
_SAFE_DROPPED_TAGS = frozenset({"script", "style", "noscript", "template", "meta", "link", "base", "title", "head"})
_MAX_LOSS_NOTES = 25
_MAX_IDENTIFIER_FINDINGS = 500  # findings listed individually; the counter keeps counting beyond this
_LINK_ACTIONS = {
    "INSECURE_LINK": ("warning", "Only https links are allowed; provide an https equivalent or record the exclusion."),
    "URL_CREDENTIAL_REMOVED": ("warning", "The URL carried credentials or a token and was removed; supply a public URL."),
    "INVALID_URL": ("warning", "The URL is not valid; correct it in the source."),
    "UNSUPPORTED_SCHEME": ("warning", "Only http(s) links can be converted; record the exclusion."),
}


@dataclass
class Options:
    code: str | None = None
    rights: Rights | None = None
    email_policy: str = "redact"  # see privacy.py; "keep" is an explicit operator decision


@dataclass
class _Ctx:
    contextid: int | None
    component: str
    filearea: str
    itemid: int


@dataclass
class _LessonBuilder:
    title: str
    source_ref: str
    source_type: str
    source_section: str
    body: str = ""
    resources: list[CimResource] = field(default_factory=list)
    description: str | None = None

    def _find_file(self, uid: str) -> CimResource | None:
        return next((r for r in self.resources if r.file is not None and r.file.uid == uid), None)

    def add_file(self, cf: CimFile, *, title: str, downloadable: bool, resource_type: str,
                 primary: bool = False, embedded: bool = False) -> CimResource:
        existing = self._find_file(cf.uid)
        if existing is not None:
            existing.downloadable = existing.downloadable or downloadable
            existing.embedded_image = existing.embedded_image or embedded
            existing.primary = existing.primary or primary
            return existing
        resource = CimResource("file", title, file=cf, primary=primary, downloadable=downloadable,
                               embedded_image=embedded, resource_type=resource_type, source_ref=cf.source_ref)
        self.resources.append(resource)
        return resource

    def add_link(self, url: str, *, title: str, provider: str | None, resource_type: str,
                 primary: bool = False, source_ref: str | None = None) -> CimResource:
        existing = next((r for r in self.resources if r.kind == "link" and r.url == url), None)
        if existing is not None:
            existing.primary = existing.primary or primary
            return existing
        resource = CimResource("link", title, url=url, primary=primary, provider=provider,
                               resource_type=resource_type, source_ref=source_ref)
        self.resources.append(resource)
        return resource


def placeholder(uid: str) -> str:
    return f"{PH_OPEN}{uid}{PH_CLOSE}"


class Converter:
    def __init__(self, backup: MoodleBackup, options: Options, limits: Limits) -> None:
        self.mb = backup
        self.options = options
        self.limits = limits
        self.files: dict[str, CimFile] = {}
        self.unsupported: list[Unsupported] = []
        self.records: list[ItemRecord] = []
        self.warnings: list[dict[str, str]] = []
        self._hashes: dict[str, tuple[str, str]] = {}
        self._referenced: set[int] = set()  # id() of FileRec objects that were looked at
        self._seen_activities: set[int] = set()
        self._current: ItemRecord | None = None  # the item being converted: losses are charged to it
        if options.email_policy not in POLICIES:
            raise ValueError(f"unknown e-mail policy {options.email_policy!r}")
        self.privacy: dict[str, object] = {
            "policyVersion": POLICY_VERSION, "emailPolicy": options.email_policy, "emailsRedacted": 0,
            "emailsKeptDocumentationDomain": 0, "emailsKeptInCode": 0, "emailsKeptByPolicy": 0,
            "identifiersFlagged": 0,
        }
        self.identifier_findings: list[dict[str, object]] = []  # {id, kind, where, inCode}; values are never kept

    # ------------------------------------------------------------------ helpers
    def warn(self, code: str, detail: str, where: str) -> None:
        self.warnings.append({"code": code, "detail": detail[:300], "where": where})

    def lose(self, what: str) -> None:
        """Charge a loss of learner content to the item being converted (it can then not be 'converted')."""
        record = self._current
        if record is None:
            return
        record.loss_count += 1
        if len(record.losses) < _MAX_LOSS_NOTES:
            record.losses.append(what[:200])

    def report(self, activity_type: str, activity_id: str, title: str, section: str, reason: str,
               severity: str | None = None, action: str | None = None, detail: str | None = None) -> None:
        default_severity, default_action = _MEDIA_ACTIONS.get(reason) or _LINK_ACTIONS.get(reason) or ("warning", "Review in the source and record a decision.")
        prefix = f"{activity_type}:"
        if activity_id.startswith(prefix) and len(activity_id) > len(prefix):
            activity_id = activity_id[len(prefix):]  # "quiz" + "quiz:27" would read "quiz:quiz:27"
        self.unsupported.append(Unsupported(activity_type, activity_id, title[:200], section, reason,
                                            severity or default_severity, action or default_action, detail))
        if reason in _LOSS_REASONS:
            self.lose(f"{reason}: {title[:80]}")

    def privacy_scan(self, value: str, where: str) -> str:
        """Apply the e-mail policy (privacy.py) to text on its way into the package."""
        scanned = scan_emails(value, self.options.email_policy)
        p = self.privacy
        p["emailsRedacted"] = int(p["emailsRedacted"]) + scanned.redacted  # type: ignore[call-overload]
        p["emailsKeptDocumentationDomain"] = int(p["emailsKeptDocumentationDomain"]) + scanned.kept_documentation  # type: ignore[call-overload]
        p["emailsKeptInCode"] = int(p["emailsKeptInCode"]) + scanned.kept_in_code  # type: ignore[call-overload]
        p["emailsKeptByPolicy"] = int(p["emailsKeptByPolicy"]) + scanned.kept_by_policy  # type: ignore[call-overload]
        if scanned.redacted:
            self.warn("PERSONAL_EMAIL_REDACTED", f"{scanned.redacted} e-mail address(es) removed from the text", where)
        if scanned.kept_by_policy:
            self.warn("PERSONAL_EMAIL_KEPT", f"{scanned.kept_by_policy} e-mail address(es) kept (--email-policy keep)", where)
        if scanned.kept_in_code:
            self.warn("EMAIL_IN_CODE_KEPT", f"{scanned.kept_in_code} e-mail-like string(s) inside code were left unchanged", where)
        # likely phone numbers / personal identifiers: FLAG for human review, never altered or copied
        flagged = scan_identifiers(scanned.text)
        for hit in flagged:
            p["identifiersFlagged"] = int(p["identifiersFlagged"]) + 1  # type: ignore[call-overload]
            if len(self.identifier_findings) < _MAX_IDENTIFIER_FINDINGS:
                self.identifier_findings.append(
                    {"id": f"P{len(self.identifier_findings) + 1:03d}", "kind": hit.kind, "where": where, "inCode": hit.in_code})
        if flagged:
            self.warn("PERSONAL_IDENTIFIER_FLAGGED",
                      f"{len(flagged)} possible phone number(s) or personal identifier(s) left unchanged for human review", where)
        return scanned.text

    def title(self, raw: str | None, fallback: str, where: str) -> str:
        value = _WS.sub(" ", _PRIVATE.sub("", raw or "")).strip()
        if value:
            value = self.privacy_scan(value, where)
        if not value:
            self.warn("TITLE_MISSING", f"no title in the source; using '{fallback}'", where)
            return fallback
        if len(value) > self.limits.max_title_chars:
            self.warn("TITLE_TRUNCATED", f"title shortened to {self.limits.max_title_chars} characters", where)
            value = value[: self.limits.max_title_chars - 1].rstrip() + "…"
        return value

    def plain(self, value: str | None, fmt: int, limit: int, where: str) -> str | None:
        if not value or not value.strip():
            return None
        out = to_plain(value, self.limits) if fmt in (0, 1) else _WS.sub(" ", value).strip()
        out = _PRIVATE.sub("", out)
        if out:
            out = self.privacy_scan(out, where)
        if len(out) > limit:
            self.warn("DESCRIPTION_TRUNCATED", f"shortened to {limit} characters", where)
            out = out[: limit - 1].rstrip() + "…"
        return out or None

    # ------------------------------------------------------------------ files
    def _hash(self, name: str) -> tuple[str, str]:
        if name not in self._hashes:
            sha1, sha256 = hashlib.sha1(), hashlib.sha256()  # noqa: S324 - sha1 only to verify Moodle's contenthash
            with self.mb.extracted.files[name].open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    sha1.update(chunk)
                    sha256.update(chunk)
            self._hashes[name] = (sha1.hexdigest(), sha256.hexdigest())
        return self._hashes[name]

    def acquire(self, rec: FileRec) -> tuple[CimFile | None, str | None, str | None]:
        """(file, problem code, detail)."""
        self._referenced.add(id(rec))
        h = rec.contenthash
        if not _HASH.match(h):
            return None, "MEDIA_MISSING", "invalid content hash in files.xml"
        blob = f"files/{h[:2]}/{h}"
        extracted = self.mb.extracted
        if blob in extracted.oversized:
            return None, "MEDIA_TOO_LARGE", f"{extracted.oversized[blob]} bytes (not extracted)"
        if blob not in extracted.files:
            return None, "MEDIA_MISSING", "the file's bytes are not in the backup"
        file_type, problem = classify(rec.filename, extracted.heads.get(blob, b""))
        if problem or file_type is None:
            return None, problem or "FILE_TYPE_NOT_ALLOWED", rec.filename.rsplit(".", 1)[-1][:20] if "." in rec.filename else "no extension"
        size = extracted.sizes[blob]
        if rec.filesize is not None and rec.filesize != size:
            return None, "MEDIA_INTEGRITY_FAILED", "size differs from files.xml"
        sha1, sha256 = self._hash(blob)
        if sha1 != h:
            return None, "MEDIA_INTEGRITY_FAILED", "content differs from its recorded hash"
        limit = self.limits.package_max_video_bytes if file_type.category == "video" else self.limits.package_max_file_bytes
        if size > limit:
            return None, "MEDIA_TOO_LARGE", f"{size} bytes"
        uid = f"{h}.{file_type.extension}"
        if uid not in self.files:
            self.files[uid] = CimFile(
                uid=uid, source_path=extracted.files[blob], original_filename=_display_name(rec.filename),
                extension=file_type.extension, category=file_type.category, media_type=file_type.media_type,
                size=size, sha256=sha256, source_licence=rec.licence, source_ref=f"file:{rec.id}",
            )
        return self.files[uid], None, None

    def attach(self, lb: _LessonBuilder, rec: FileRec, owner_type: str, *, downloadable: bool,
               resource_type: str, primary: bool = False) -> CimFile | None:
        cf, problem, detail = self.acquire(rec)
        if cf is None:
            self.report(owner_type, f"file:{rec.id}", _display_name(rec.filename), lb.source_section, problem or "MEDIA_MISSING", detail=f"in {lb.source_ref}: {detail}")
            return None
        lb.add_file(cf, title=self.title(_display_name(rec.filename), f"file {rec.id}", lb.source_ref),
                    downloadable=downloadable, resource_type=resource_type, primary=primary)
        return cf

    # ------------------------------------------------------------------ text rendering
    def render(self, value: str | None, fmt: int, ctx: _Ctx, lb: _LessonBuilder) -> str:
        if not value or not value.strip():
            return ""
        value = _PRIVATE.sub("�", value)
        files = self.mb.files

        def image(path: str, alt: str) -> str | None:
            rec = files.lookup(ctx.contextid, ctx.component, ctx.filearea, ctx.itemid, path)
            if rec is None:
                self.report("embedded_file", f"{lb.source_ref}:{path}", path.rsplit("/", 1)[-1], lb.source_section,
                            "MEDIA_MISSING", detail="referenced from the text but not listed in files.xml")
                return None
            cf, problem, detail = self.acquire(rec)
            if cf is None:
                self.report("embedded_file", f"file:{rec.id}", _display_name(rec.filename), lb.source_section,
                            problem or "MEDIA_MISSING", detail=f"in {lb.source_ref}: {detail}")
                return None
            shown = _display_name(rec.filename)
            if cf.category != "image":
                lb.add_file(cf, title=self.title(shown, cf.uid, lb.source_ref), downloadable=True, resource_type="attachment")
                return escape_text(alt or shown)
            lb.add_file(cf, title=self.title(shown, cf.uid, lb.source_ref), downloadable=False,
                        resource_type="image", embedded=True)
            safe_alt = alt or shown.rsplit(".", 1)[0]
            safe_alt = safe_alt.replace("[", "(").replace("]", ")").replace("\n", " ")[:200]
            return f"![{safe_alt}]({placeholder(cf.uid)})"

        def link_file(path: str, link_text: str) -> str | None:
            rec = files.lookup(ctx.contextid, ctx.component, ctx.filearea, ctx.itemid, path)
            if rec is None:
                self.report("embedded_file", f"{lb.source_ref}:{path}", path.rsplit("/", 1)[-1], lb.source_section,
                            "MEDIA_MISSING", detail="linked from the text but not listed in files.xml")
                return None
            cf = self.attach(lb, rec, "embedded_file", downloadable=True, resource_type="attachment")
            label = link_text or escape_text(_display_name(rec.filename))
            return f"{label} (attached file)" if cf is not None else label

        if fmt == 2:
            markdown = plain_to_markdown(value)
        elif fmt == 4:
            self.warn("MARKDOWN_PASSTHROUGH", "Markdown kept as written; raw HTML in it is not converted", lb.source_ref)
            markdown = self._markdown_images(value, image, lb)
        else:
            if fmt == 0 and "<" not in value:
                markdown = plain_to_markdown(value)
            else:
                result = html_to_markdown(value, image, link_file, self.limits)
                for code, detail in result.warnings:
                    self.warn(code, detail, lb.source_ref)
                    if code in _LOSS_WARNINGS or (code == "HTML_ELEMENT_REMOVED" and detail.split(" x")[0] not in _SAFE_DROPPED_TAGS):
                        self.lose(f"{code}: {detail[:80]}")
                for embed in result.embeds:
                    self._embed(embed, ctx, lb)
                markdown = result.markdown
        return markdown

    def _markdown_images(self, value: str, image, lb: _LessonBuilder) -> str:  # type: ignore[no-untyped-def]
        pattern = re.compile(r"!\[([^\]\n]*)\]\(@@PLUGINFILE@@/([^)\s]+)\)")

        def swap(match: re.Match[str]) -> str:
            from urllib.parse import unquote

            replaced = image("/" + unquote(match.group(2)), match.group(1))
            return replaced if replaced is not None else escape_text(match.group(1))

        out = pattern.sub(swap, value)
        # any other image reference would be refused by the importer (external images): make it a link
        other = re.compile(r"!\[([^\]\n]*)\]\((?!" + re.escape(PH_OPEN) + r")")
        if other.search(out):
            self.warn("IMAGE_EXTERNAL_AS_LINK", "external images in Markdown were turned into links", lb.source_ref)
            out = other.sub(r"[\1](", out)
        if "@@PLUGINFILE@@" in out:
            n = out.count("@@PLUGINFILE@@")
            self.warn("MARKDOWN_PLUGINFILE_LINK", "file links inside Markdown are not converted", lb.source_ref)
            self.report("embedded_file", f"{lb.source_ref}:markdown", "File links in Markdown text", lb.source_section,
                        "FILE_LINK_NOT_CONVERTED", detail=f"{n} reference(s) in {lb.source_ref}")
            out = out.replace("@@PLUGINFILE@@/", "")
        return out

    def _embed(self, embed, ctx: _Ctx, lb: _LessonBuilder) -> None:  # type: ignore[no-untyped-def]
        if embed.pluginfile is not None:
            rec = self.mb.files.lookup(ctx.contextid, ctx.component, ctx.filearea, ctx.itemid, embed.pluginfile)
            if rec is None:
                self.report("embedded_media", f"{lb.source_ref}:{embed.pluginfile}", embed.pluginfile.rsplit("/", 1)[-1],
                            lb.source_section, "MEDIA_MISSING", detail="embedded but not listed in files.xml")
                return
            cf, problem, detail = self.acquire(rec)
            if cf is None:
                self.report("embedded_media", f"file:{rec.id}", _display_name(rec.filename), lb.source_section,
                            problem or "MEDIA_MISSING", detail=f"in {lb.source_ref}: {detail}")
                return
            kind = "video" if cf.category == "video" else "attachment"
            lb.add_file(cf, title=self.title(_display_name(rec.filename), cf.uid, lb.source_ref),
                        downloadable=cf.category != "video", resource_type=kind)
            return
        if embed.url is None or embed.problem == "INSECURE_LINK":
            self.report("embedded_media", f"{lb.source_ref}:{embed.tag}", f"{embed.tag} embed", lb.source_section,
                        embed.problem or "INVALID_URL", detail=f"in {lb.source_ref}" + (f": host {host_of(embed.url)}" if embed.url else ""))
            return
        video = video_reference(embed.url)
        if video is not None:
            provider, canonical = video
            lb.add_link(canonical, title=f"{_PROVIDER_LABELS.get(provider, provider)} video", provider=provider, resource_type="video",
                        source_ref=f"{lb.source_ref}:{embed.tag}")
        else:
            host = host_of(embed.url)
            lb.add_link(embed.url, title=f"Embedded content ({host})", provider="external", resource_type="embed",
                        source_ref=f"{lb.source_ref}:{embed.tag}")
        self.warn("EMBED_CONVERTED_TO_LINK", f"{embed.tag} -> link resource", lb.source_ref)

    # ------------------------------------------------------------------ lesson finishing
    def finish(self, lb: _LessonBuilder, preferred: str) -> list[CimLesson]:
        """Decide the lesson type, enforce the resource cap and body size (splitting at headings)."""
        body = self.privacy_scan(lb.body.strip(), lb.source_ref)
        lesson_type = preferred
        primary = next((r for r in lb.resources if r.primary), None)
        if preferred == "text" and not body:
            videos = [r for r in lb.resources if r.resource_type == "video"]
            links = [r for r in lb.resources if r.kind == "link"]
            attachments = [r for r in lb.resources if r.kind == "file" and not r.embedded_image]
            if videos:
                lesson_type, primary = "video", videos[0]
            elif links:
                lesson_type, primary = "link", links[0]
            elif attachments:
                body = "Attached files:\n\n" + "\n".join("- " + escape_text(r.title) for r in attachments)
                self.warn("BODY_FROM_ATTACHMENTS", "the source has no text; the lesson lists its attached files", lb.source_ref)
            else:
                return []
            if primary is not None:
                primary.primary = True
        if primary is not None:
            lb.resources.remove(primary)
            lb.resources.insert(0, primary)

        # resource cap
        cap = self.limits.max_resources_per_lesson
        if len(lb.resources) > cap:
            for dropped in lb.resources[cap:]:
                self.report("lesson_resource", dropped.source_ref or lb.source_ref, dropped.title, lb.source_section,
                            "RESOURCE_LIMIT", detail=f"in {lb.source_ref}")
                if dropped.file is not None and dropped.embedded_image:
                    body = re.sub(r"!\[([^\]\n]*)\]\(" + re.escape(placeholder(dropped.file.uid)) + r"\)", r"\1", body)
            lb.resources = lb.resources[:cap]

        parts = self._split(body)
        if parts is None:
            self.report(lb.source_type, lb.source_ref, lb.title, lb.source_section, "CONTENT_TOO_LARGE", severity="error",
                        action="A single block of the text exceeds the lesson limit; split it in the source.")
            return []
        lessons: list[CimLesson] = []
        for index, part in enumerate(parts):
            title = lb.title if len(parts) == 1 else self.title(f"{lb.title} (part {index + 1})", lb.title, lb.source_ref)
            if index == 0:
                resources = [r for r in lb.resources if not r.embedded_image or (r.file and placeholder(r.file.uid) in part)]
            else:
                resources = [r for r in lb.resources if r.embedded_image and r.file and placeholder(r.file.uid) in part]
            lessons.append(CimLesson(title=title, type=lesson_type if index == 0 else "text", body=part,
                                     resources=resources, source_ref=lb.source_ref, source_type=lb.source_type,
                                     description=lb.description if index == 0 else None))
        if len(parts) > 1:
            self.warn("LESSON_SPLIT", f"split into {len(parts)} lessons at headings (size limit)", lb.source_ref)
        return lessons

    def _measure(self, body: str) -> tuple[int, int]:
        extra = body.count(PH_OPEN) * 80  # a placeholder becomes a relative path of up to ~80 characters
        return len(body) + extra, len(body.encode("utf-8")) + extra

    def _fits(self, body: str) -> bool:
        chars, size = self._measure(body)
        return chars <= self.limits.max_markdown_chars and size <= self.limits.max_body_bytes

    def _split(self, body: str) -> list[str] | None:
        if self._fits(body):
            return [body]
        chunks = [c for c in re.split(r"(?m)^(?=#{1,2} )", body) if c.strip()]
        parts: list[str] = []
        current = ""
        for chunk in chunks:
            if not self._fits(chunk):
                return None
            candidate = (current + chunk) if current else chunk
            if self._fits(candidate):
                current = candidate
            else:
                parts.append(current.strip())
                current = chunk
        if current.strip():
            parts.append(current.strip())
        return parts

    # ------------------------------------------------------------------ mappers
    def map_activity(self, act: Activity, section_label: str) -> list[tuple[str, object]]:
        ref = f"{act.modulename}:{act.moduleid}"
        name_from_data = text(act.data, "name") if act.data is not None else None
        title = self.title(name_from_data or act.title, ref, ref)
        record = ItemRecord(ref, act.modulename, title, section_label, "unsupported")
        self.records.append(record)
        if not act.included:
            self.report(act.modulename, ref, title, section_label, "EXCLUDED_FROM_BACKUP", "info",
                        "The activity was excluded when the backup was made; re-export including it if needed.")
            return []
        if act.missing:
            self.report(act.modulename, ref, title, section_label, "ACTIVITY_DATA_MISSING", "error",
                        "The backup lists the activity but its data is missing; re-export the backup.")
            return []
        if not act.visible or act.stealth:
            self.report(act.modulename, ref, title, section_label, "HIDDEN_IN_SOURCE", "warning",
                        "Hidden content is not converted; unhide it in Moodle and re-export if it should be included.",
                        detail="available but not shown on the course page" if act.stealth else "hidden from students")
            return []
        if act.modulename not in CONTENT_MODULES:
            reason, severity, action = UNSUPPORTED_MODULES.get(act.modulename, _UNKNOWN)
            detail = None if act.modulename in UNSUPPORTED_MODULES else f"plugin mod_{act.modulename}"
            self.report(act.modulename, ref, title, section_label, reason, severity, action, detail)
            return []
        mapper = getattr(self, f"_map_{act.modulename}")
        self._current = record
        try:
            units: list[tuple[str, object]] = mapper(act, title, ref, section_label, record)
            if act.completion > 0:
                self.report(act.modulename, ref, title, section_label, "COMPLETION_RULE_NOT_CARRIED", "warning",
                            "Completion tracking is not carried over; configure it in AgnoHire if it matters.")
            if act.restricted:
                self.report(act.modulename, ref, title, section_label, "ACCESS_RESTRICTION_NOT_CARRIED", "warning",
                            "The activity had an access restriction (date, grade, group...) in Moodle; it is now "
                            "unrestricted. Confirm that is acceptable before publishing.")
        finally:
            self._current = None
        lessons = [lesson for kind, payload in units for lesson in ([payload] if kind == "lesson" else payload.lessons)]  # type: ignore[union-attr]
        record.lessons = lessons
        self._settle(record)
        return units

    @staticmethod
    def _settle(record: ItemRecord) -> None:
        """Final status of an item: unsupported (no lesson), partial (lesson but content lost) or converted."""
        if not record.lessons:
            return
        if record.status == "unsupported":
            record.status = "converted"
        if record.loss_count and record.status == "converted":
            record.status = "partial"
            record.notes.append(f"{record.loss_count} part(s) of the source were not converted (see the unsupported list)")

    def _lb(self, title: str, ref: str, kind: str, section_label: str) -> _LessonBuilder:
        return _LessonBuilder(title=title, source_ref=ref, source_type=kind, source_section=section_label)

    def _empty(self, kind: str, ref: str, title: str, section_label: str) -> None:
        self.report(kind, ref, title, section_label, "EMPTY_CONTENT", "info",
                    "The activity has no convertible content; record the exclusion.")

    def _map_page(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        lb = self._lb(title, ref, "page", section_label)
        lb.body = self.render(text(data, "content"), _fmt(integer(data, "contentformat")),
                              _Ctx(act.contextid, "mod_page", "content", 0), lb)
        lb.description = self.plain(text(data, "intro"), _fmt(integer(data, "introformat")), self.limits.max_description_chars, ref)
        lessons = self.finish(lb, "text")
        if not lessons:
            self._empty("page", ref, title, section_label)
        return [("lesson", lesson) for lesson in lessons]

    def _map_label(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        lb = self._lb(title, ref, "label", section_label)
        lb.body = self.render(text(data, "intro"), _fmt(integer(data, "introformat")),
                              _Ctx(act.contextid, "mod_label", "intro", 0), lb)
        lessons = self.finish(lb, "text")
        if not lessons:
            self._empty("label", ref, title, section_label)
        return [("lesson", lesson) for lesson in lessons]

    def _map_book(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        chapters = data.findall("chapters/chapter") if data is not None else []
        ordered = sorted(chapters, key=lambda c: (integer(c, "pagenum") or 0, int(c.get("id") or 0) if (c.get("id") or "").isdigit() else 0))
        lessons: list[CimLesson] = []
        for chapter in ordered:
            chapter_id = chapter.get("id") or "?"
            chapter_ref = f"book_chapter:{chapter_id}"
            chapter_title = self.title(text(chapter, "title"), f"{title} chapter {chapter_id}", chapter_ref)
            if (integer(chapter, "hidden") or 0) == 1:
                self.report("book_chapter", chapter_ref, chapter_title, section_label, "HIDDEN_IN_SOURCE", "warning",
                            "Hidden chapters are not converted; unhide it in Moodle and re-export if it should be included.",
                            detail=f"in {ref}")
                record.notes.append(f"hidden chapter '{chapter_title}' excluded on purpose (hidden from students)")
                continue
            if (integer(chapter, "subchapter") or 0) == 1:
                record.notes.append(f"subchapter '{chapter_title}' flattened")
            lb = self._lb(chapter_title, chapter_ref, "book_chapter", section_label)
            itemid = int(chapter_id) if chapter_id.isdigit() else 0
            lb.body = self.render(text(chapter, "content"), _fmt(integer(chapter, "contentformat")),
                                  _Ctx(act.contextid, "mod_book", "chapter", itemid), lb)
            chapter_lessons = self.finish(lb, "text")
            if not chapter_lessons:
                self._empty("book_chapter", chapter_ref, chapter_title, section_label)
            lessons.extend(chapter_lessons)
        if not lessons:
            self._empty("book", ref, title, section_label)
            return []
        description = self.plain(text(data, "intro"), _fmt(integer(data, "introformat")), self.limits.max_description_chars, ref)
        return [("book", CimSection(title=title, lessons=lessons, source_ref=ref, description=description))]

    def _map_resource(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        files = self.mb.files.area(act.contextid, "mod_resource", "content", 0)
        if not files:
            self.report("resource", ref, title, section_label, "MEDIA_MISSING", detail="the resource has no file")
            return []
        main = min(files, key=lambda r: (0 if r.sortorder == 1 else (1 if r.sortorder > 0 else 2), r.filepath, r.filename))
        extras = [r for r in files if r is not main]
        for extra in extras:
            self._referenced.add(id(extra))
        if extras:
            self.report("resource", ref, title, section_label, "RESOURCE_EXTRA_FILES", "info",
                        "Only the main file of a resource is converted; add the other files separately if needed.",
                        detail=f"{len(extras)} additional file(s)")
        lb = self._lb(title, ref, "resource", section_label)
        intro = self.render(text(data, "intro"), _fmt(integer(data, "introformat")), _Ctx(act.contextid, "mod_resource", "intro", 0), lb)
        cf, problem, detail = self.acquire(main)
        if cf is None:
            self.report("resource", ref, title, section_label, problem or "MEDIA_MISSING", detail=detail)
            return []
        lb.description = self.plain(text(data, "intro"), _fmt(integer(data, "introformat")), self.limits.max_description_chars, ref)
        if cf.category == "document":
            lb.add_file(cf, title=title, downloadable=True, resource_type="reading", primary=True)
            lb.body = intro
            lessons = self.finish(lb, "document")
        elif cf.category == "video":
            lb.add_file(cf, title=title, downloadable=False, resource_type="video", primary=True)
            lb.body = intro
            lessons = self.finish(lb, "video")
        elif cf.category == "image":
            lb.add_file(cf, title=title, downloadable=False, resource_type="image", embedded=True)
            alt = title.replace("[", "(").replace("]", ")")
            lb.body = (intro + "\n\n" if intro else "") + f"![{alt}]({placeholder(cf.uid)})"
            lessons = self.finish(lb, "text")
        else:  # txt / csv
            lb.add_file(cf, title=title, downloadable=True, resource_type="attachment")
            lb.body = intro
            lessons = self.finish(lb, "text")
        return [("lesson", lesson) for lesson in lessons]

    def _map_folder(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        lb0 = self._lb(title, ref, "folder", section_label)
        intro = self.render(text(data, "intro"), _fmt(integer(data, "introformat")), _Ctx(act.contextid, "mod_folder", "intro", 0), lb0)
        accepted: list[tuple[FileRec, CimFile]] = []
        for rec in self.mb.files.area(act.contextid, "mod_folder", "content", 0):
            cf, problem, detail = self.acquire(rec)
            shown = (rec.filepath.strip("/") + "/" if rec.filepath.strip("/") else "") + rec.filename
            if cf is None:
                self.report("folder_file", f"file:{rec.id}", _display_name(shown), section_label, problem or "MEDIA_MISSING", detail=f"in {ref}: {detail}")
                continue
            accepted.append((rec, cf))
        if not accepted and not intro:
            self._empty("folder", ref, title, section_label)
            return []
        room = self.limits.max_resources_per_lesson - len(lb0.resources)
        room = max(room, 1)
        chunks = [accepted[i : i + room] for i in range(0, len(accepted), room)] or [[]]
        out: list[tuple[str, object]] = []
        for index, chunk in enumerate(chunks):
            part_title = title if len(chunks) == 1 else self.title(f"{title} (part {index + 1})", title, ref)
            lb = lb0 if index == 0 else self._lb(part_title, ref, "folder", section_label)
            lb.title = part_title
            listing = "\n".join(
                "- " + escape_text(_display_name((rec.filepath.strip("/") + "/" if rec.filepath.strip("/") else "") + rec.filename))
                for rec, _ in chunk
            )
            lb.body = "\n\n".join(p for p in ((intro if index == 0 else ""), listing) if p)
            for rec, cf in chunk:
                lb.add_file(cf, title=self.title(_display_name(rec.filename), cf.uid, ref), downloadable=True, resource_type="attachment")
            lb.description = self.plain(text(data, "intro"), _fmt(integer(data, "introformat")), self.limits.max_description_chars, ref) if index == 0 else None
            out.extend(("lesson", lesson) for lesson in self.finish(lb, "text"))
        return out

    def _map_url(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        cleaned = clean_url(text(data, "externalurl"), self.limits.max_url_chars)
        if cleaned.url is None or cleaned.problem == "INSECURE_LINK":
            self.report("url", ref, title, section_label, cleaned.problem or "INVALID_URL",
                        detail=f"host {host_of(cleaned.url)}" if cleaned.url else None)
            return []
        if cleaned.changed:
            self.warn("TRACKING_PARAMETERS_REMOVED", "tracking parameters removed from the URL", ref)
        lb = self._lb(title, ref, "url", section_label)
        lb.body = self.render(text(data, "intro"), _fmt(integer(data, "introformat")), _Ctx(act.contextid, "mod_url", "intro", 0), lb)
        lb.description = self.plain(text(data, "intro"), _fmt(integer(data, "introformat")), self.limits.max_description_chars, ref)
        video = video_reference(cleaned.url)
        if video is not None:
            provider, canonical = video
            if canonical != cleaned.url:
                self.warn("VIDEO_URL_NORMALISED", f"{provider} URL normalised to its watch page", ref)
            lb.add_link(canonical, title=title, provider=provider, resource_type="video", primary=True, source_ref=ref)
            lessons = self.finish(lb, "video")
        else:
            lb.add_link(cleaned.url, title=title, provider="external", resource_type="reference", primary=True, source_ref=ref)
            lessons = self.finish(lb, "link")
        return [("lesson", lesson) for lesson in lessons]

    def _map_assign(self, act: Activity, title: str, ref: str, section_label: str, record: ItemRecord) -> list[tuple[str, object]]:
        data = act.data
        lb = self._lb(title, ref, "assign", section_label)
        lb.body = self.render(text(data, "intro"), _fmt(integer(data, "introformat")), _Ctx(act.contextid, "mod_assign", "intro", 0), lb)
        for rec in self.mb.files.area(act.contextid, "mod_assign", "introattachment", 0):
            self.attach(lb, rec, "assign_attachment", downloadable=True, resource_type="attachment")
        lb.description = "Assignment instructions (information only: submission and grading are not part of this package)"
        lessons = self.finish(lb, "text")
        if not lessons:
            self._empty("assign", ref, title, section_label)
            return []
        record.status = "partial"
        self.report("assign", ref, title, section_label, "ASSIGNMENT_SUBMISSION_NOT_SUPPORTED", "info",
                    "Instructions were converted as information only; create a coursework assignment in LMS-AH if submissions are needed.",
                    detail="submission, grading and dates were not read")
        return [("lesson", lesson) for lesson in lessons]

    # ------------------------------------------------------------------ course
    def run(self) -> CimCourse:
        mb = self.mb
        course_title = self.title(mb.course.fullname or mb.info.original_fullname, "", "course")
        if not course_title:
            raise ConversionRefused("COURSE_TITLE_MISSING", "The course has no full name.")
        code = self.options.code or _derive_code(mb.course.shortname or mb.info.original_shortname)
        if not code or not _CODE.match(code):
            raise ConversionRefused("COURSE_CODE_MISSING", "No usable course code; pass --code (A-Z, 0-9, '-').")
        description = self.plain(mb.course.summary, mb.course.summaryformat, self.limits.max_course_description_chars, "course")
        structure = [dict(issue) for issue in mb.structure_issues]
        for issue in structure:
            self.warn(issue["code"], issue["detail"], "backup")
        if mb.course.summary and "@@PLUGINFILE@@" in mb.course.summary:
            self.warn("COURSE_SUMMARY_FILES_DROPPED", "images and files in the course summary are not converted", "course")
            structure.append({"code": "COURSE_SUMMARY_FILES_DROPPED", "severity": "warning",
                              "detail": "images and files in the course summary are not converted"})

        modules: list[CimModule] = []
        self.section_issues: list[dict[str, str]] = []
        listed = {a.moduleid for a in mb.info.content_activities}
        sequenced: set[int] = set()
        section_ids = {s.id for s in mb.sections}
        course_format = (mb.course.format or "topics").lower()
        for section in mb.sections:
            module = self._section(section, course_format, sequenced)
            if module is not None:
                modules.append(module)
        # activities listed in the backup but not placed by any section
        for moduleid in sorted(listed - sequenced):
            act = mb.activities[moduleid]
            if act.sectionid not in section_ids:
                title = self.title(act.title, f"{act.modulename}:{moduleid}", f"{act.modulename}:{moduleid}")
                self.records.append(ItemRecord(f"{act.modulename}:{moduleid}", act.modulename, title, "(none)", "unsupported"))
                self.report(act.modulename, f"{act.modulename}:{moduleid}", title, "(none)", "ORPHAN_ACTIVITY", "error",
                            "The activity belongs to no section in the backup; place it in a section and re-export.")
        structure.extend(self.section_issues)
        if mb.question_count:
            self.records.append(ItemRecord("question_bank", "question_bank", "Question bank", "(course)", "unsupported"))
            self.report("question_bank", "questions.xml", f"Question bank ({mb.question_count} questions)", "(course)",
                        "ASSESSMENT_NOT_SUPPORTED", "warning",
                        "Question banks are not converted; questions, answers and feedback were counted only, never read into the output.")
        return CimCourse(
            title=course_title, code=code, description=description, modules=modules,
            source=self._source(), rights=self.options.rights, unsupported=self.unsupported,
            records=self.records, warnings=self.warnings, files=self.files, file_stats=self._file_stats(),
            structure_issues=structure, privacy=dict(self.privacy), identifier_findings=list(self.identifier_findings),
        )

    def _section(self, section: Section, course_format: str, sequenced: set[int]) -> CimModule | None:
        mb = self.mb
        ref = f"section:{section.id}"
        if section.name and section.name.strip():
            module_title = self.title(section.name, ref, ref)
        else:
            fallback = "General" if section.number == 0 else (f"Week {section.number}" if course_format == "weeks" else f"Topic {section.number}")
            module_title = fallback
            self.warn("SECTION_TITLE_DEFAULTED", f"section has no name; using Moodle's default '{fallback}'", ref)
        label = f"#{section.number} {module_title}"
        order = list(dict.fromkeys(section.sequence))
        extra = sorted(
            a.moduleid for a in mb.activities.values()
            if a.sectionid == section.id and a.moduleid not in order and a.moduleid not in sequenced
        )
        if extra:
            self.warn("ORDER_UNKNOWN", f"{len(extra)} activit(y/ies) not in the section sequence were appended", ref)
        order += extra

        if not section.visible or section.component:
            reason = "HIDDEN_IN_SOURCE" if not section.visible else "DELEGATED_SECTION"
            action = ("Hidden sections are not converted; unhide in Moodle and re-export if they should be included."
                      if reason == "HIDDEN_IN_SOURCE" else "Delegated sections are not converted; flatten in Moodle and re-export.")
            self.records.append(ItemRecord(ref, "section", module_title, label, "unsupported"))
            self.report("section", ref, module_title, label, reason, "warning", action)
            for moduleid in order:
                sequenced.add(moduleid)
                act = mb.activities.get(moduleid)
                title = self.title(act.title if act else None, f"module:{moduleid}", f"module:{moduleid}")
                kind = act.modulename if act else "unknown"
                self.records.append(ItemRecord(f"{kind}:{moduleid}", kind, title, label, "unsupported"))
                self.report(kind, f"{kind}:{moduleid}", title, label, reason, "warning", action, detail=f"inside {ref}")
            return None

        if section.restricted:
            self.report("section", ref, module_title, label, "ACCESS_RESTRICTION_NOT_CARRIED", "warning",
                        "The section had an access restriction in Moodle; it is now unrestricted. Confirm that is "
                        "acceptable before publishing.")
            self.section_issues.append({"code": "SECTION_RESTRICTION_NOT_CARRIED", "severity": "warning",
                                        "detail": f"{module_title[:80]}: access restriction not carried over"})
        units: list[tuple[str, object]] = []
        summary = (section.summary or "").strip()
        if summary:
            record = ItemRecord(f"{ref}:summary", "section_summary", module_title, label, "unsupported")
            self.records.append(record)
            self._current = record
            try:
                lb = self._lb(module_title, f"{ref}:summary", "section_summary", label)
                lb.body = self.render(summary, section.summaryformat, _Ctx(mb.course.contextid, "course", "section", section.id), lb)
                lessons = self.finish(lb, "text")
            finally:
                self._current = None
            record.lessons = lessons
            self._settle(record)
            if not lessons:
                self._empty("section_summary", f"{ref}:summary", module_title, label)
            units.extend(("lesson", lesson) for lesson in lessons)

        for moduleid in order:
            if moduleid in sequenced:
                continue
            sequenced.add(moduleid)
            act = mb.activities.get(moduleid)
            if act is None:
                self.records.append(ItemRecord(f"module:{moduleid}", "unknown", f"module:{moduleid}", label, "unsupported"))
                self.report("unknown", f"module:{moduleid}", f"module:{moduleid}", label, "ACTIVITY_DATA_MISSING", "error",
                            "The section lists an activity that is not in the backup; re-export the backup.")
                continue
            units.extend(self.map_activity(act, label))

        sections: list[CimSection] = []
        pending: list[CimLesson] = []
        used_titles: set[str] = set()

        def flush() -> None:
            if not pending:
                return
            title = module_title if module_title not in used_titles else self.title(f"{module_title} (continued)", module_title, ref)
            used_titles.add(module_title)
            sections.append(CimSection(title=title, lessons=list(pending), source_ref=ref))
            pending.clear()

        for kind, payload in units:
            if kind == "lesson":
                pending.append(payload)  # type: ignore[arg-type]
            else:
                flush()
                sections.append(payload)  # type: ignore[arg-type]
        flush()
        if not sections:
            self.warn("SECTION_EMPTY", "no convertible content in this section; no module was created", ref)
            return None
        return CimModule(title=module_title, sections=sections, source_ref=ref)

    def _source(self) -> dict[str, object]:
        info = self.mb.info
        return {
            "moodleRelease": info.moodle_release,
            "moodleVersion": info.moodle_version,
            "backupRelease": info.backup_release,
            "backupDate": info.backup_date,
            "backupType": info.backup_type,
            "courseShortname": self.mb.course.shortname,
            "courseFullname": self.mb.course.fullname,
            "courseFormat": self.mb.course.format,
        }

    def _file_stats(self) -> dict[str, object]:
        unreferenced: dict[str, int] = {}
        authors = 0
        for rec in self.mb.files.records:
            if rec.has_author:
                authors += 1
            if id(rec) not in self._referenced:
                key = f"{rec.component}/{rec.filearea}"
                unreferenced[key] = unreferenced.get(key, 0) + 1
        licences: dict[str, int] = {}
        for cf in self.files.values():
            key = cf.source_licence or "(none)"
            licences[key] = licences.get(key, 0) + 1
        return {
            "filesListed": len(self.mb.files.records),
            "filesAccepted": len(self.files),  # passed every check; only those used by a lesson are packaged
            "unreferencedByArea": dict(sorted(unreferenced.items())),
            "licenceCodesOfPackagedFiles": dict(sorted(licences.items())),
            "authorFieldPresent": authors,
            "authorNamesWithheld": True,
        }


def _fmt(value: int | None) -> int:
    return value if value in (0, 1, 2, 4) else 1


def _display_name(name: str) -> str:
    return _WS.sub(" ", _PRIVATE.sub("", re.sub(r"[\x00-\x1f\x7f]", "", name))).strip()[:200] or "file"


def _derive_code(shortname: str | None) -> str:
    value = re.sub(r"[^A-Z0-9]+", "-", (shortname or "").upper()).strip("-")
    return value[:50].rstrip("-")


def convert(backup: MoodleBackup, options: Options, limits: Limits) -> CimCourse:
    return Converter(backup, options, limits).run()
