"""Conservative, deterministic associations of pending report observations."""

from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from unicodedata import normalize

from ..extraction.validation_schema import ExtractedLesion, Extraction
from .schema import TrackingInput


def _key(value: str | None) -> str | None:
    if value is None:
        return None
    return " ".join(normalize("NFC", value).casefold().split()) or None


def _organ(lesion: ExtractedLesion) -> str | None:
    return lesion.organ if lesion.organ != "unknown" else None


@dataclass
class _Track:
    track_id: str
    organ: str | None = None
    location: str | None = None
    marker: str | None = None
    history: list[dict] = field(default_factory=list)
    last_lesion: ExtractedLesion | None = None
    last_visit: int = -1

    def observe(self, lesion: ExtractedLesion, report: Extraction, visit: int) -> None:
        self.organ = self.organ or _organ(lesion)
        self.location = self.location or _key(lesion.location)
        self.marker = self.marker or _key(lesion.reported_lesion_id)
        self.history.append(
            {
                "document_id": report.document_id,
                "exam_date": report.exam_date,
                "lesion_id": lesion.lesion_id,
                "presence": lesion.presence,
                "current_size_mm": lesion.current_size_mm,
                "current_axis": lesion.current_axis,
            }
        )
        self.last_lesion = lesion
        self.last_visit = visit


@dataclass
class _Proposal:
    candidates: list[str]
    method: str
    ambiguous: bool = False


def _compatible(track: _Track, lesion: ExtractedLesion) -> bool:
    return all(
        first is None or second is None or first == second
        for first, second in (
            (track.organ, _organ(lesion)),
            (track.location, _key(lesion.location)),
        )
    )


def _same_site(track: _Track, lesion: ExtractedLesion) -> bool:
    return bool(
        track.organ
        and track.location
        and track.organ == _organ(lesion)
        and track.location == _key(lesion.location)
    )


def _usable_measurement(lesion: ExtractedLesion) -> bool:
    return (
        lesion.current_axis != "unknown"
        and lesion.current_size_mm is not None
        and (
            (lesion.presence == "present" and lesion.current_size_mm > 0)
            or (lesion.presence == "absent" and lesion.current_size_mm == 0)
        )
        and {"current_size_mm", "current_axis"} <= lesion.source_evidence.keys()
        and not {
            "ambiguous_temporality",
            "ambiguous_association",
            "conflicting_evidence",
        }.intersection(lesion.review_reasons)
    )


def _historical_agreement(track: _Track, lesion: ExtractedLesion, visit: int) -> bool:
    last = track.last_lesion
    return (
        track.last_visit == visit - 1
        and last is not None
        and _usable_measurement(last)
        and lesion.previous_size_mm is not None
        and lesion.previous_size_mm == last.current_size_mm
        and lesion.previous_axis == last.current_axis
        and {"previous_size_mm", "previous_axis"} <= lesion.source_evidence.keys()
        and not {
            "ambiguous_temporality",
            "ambiguous_association",
            "conflicting_evidence",
        }.intersection(lesion.review_reasons)
    )


def _propose(lesion: ExtractedLesion, tracks: list[_Track], visit: int) -> _Proposal:
    marker = _key(lesion.reported_lesion_id)
    marked = [track for track in tracks if marker and track.marker == marker]
    if marked:
        reliable = len(marked) == 1 and _compatible(marked[0], lesion)
        return _Proposal(
            [track.track_id for track in marked],
            "reported_marker" if reliable else "conflicting_marker",
            not reliable,
        )

    plausible = [track for track in tracks if _compatible(track, lesion)]
    exact = [track for track in plausible if _same_site(track, lesion)]
    # A different explicit marker at the same site could denote another lesion
    # or a renumbering. Keep that uncertainty visible.
    if marker and any(track.marker for track in plausible):
        return _Proposal(
            [track.track_id for track in plausible], "unrecognized_marker", True
        )
    if len(exact) == 1 and len(plausible) == 1:
        last = exact[0].last_lesion
        if (
            exact[0].last_visit == visit - 1
            and last is not None
            and _usable_measurement(last)
            and lesion.previous_axis == last.current_axis
            and lesion.previous_size_mm is not None
            and lesion.previous_size_mm != last.current_size_mm
        ):
            return _Proposal([exact[0].track_id], "historical_size_conflict", True)
        return _Proposal([exact[0].track_id], "anatomical_site")
    if len(exact) > 1 and len(exact) == len(plausible):
        matching_sizes = [
            track for track in exact if _historical_agreement(track, lesion, visit)
        ]
        # Missing or incomparable historical measurements cannot rule out a candidate.
        comparable = all(
            track.last_visit == visit - 1
            and track.last_lesion is not None
            and _usable_measurement(track.last_lesion)
            and track.last_lesion.current_axis == lesion.previous_axis
            for track in exact
        )
        if comparable and len(matching_sizes) == 1:
            return _Proposal(
                [matching_sizes[0].track_id], "site_and_previous_measurement"
            )
    if plausible:
        return _Proposal(
            [track.track_id for track in plausible], "ambiguous_anatomy", True
        )
    if not marker and (not _organ(lesion) or not _key(lesion.location)):
        return _Proposal([], "insufficient_identity", True)
    return _Proposal([], "first_observation")


def _change(track: _Track, lesion: ExtractedLesion, visit: int) -> dict:
    last = track.last_lesion
    assert last is not None
    result = {
        "reference": track.history[-1].copy(),
        "delta_mm": None,
        "delta_percent": None,
        "reason": None,
    }
    if track.last_visit != visit - 1:
        result["reason"] = "observation_gap"
    elif not (_usable_measurement(last) and _usable_measurement(lesion)):
        result["reason"] = "unusable_measurement"
    elif last.current_axis != lesion.current_axis:
        result["reason"] = "axis_mismatch"
    elif lesion.previous_size_mm is not None and not _historical_agreement(
        track, lesion, visit
    ):
        result["reason"] = "historical_measurement_conflict"
    else:
        with localcontext() as context:
            context.prec = 32
            previous = Decimal(str(last.current_size_mm))
            current = Decimal(str(lesion.current_size_mm))
            difference = current - previous
            result["delta_mm"] = str(difference)
            if previous == 0:
                result["reason"] = "zero_reference"
            else:
                result["delta_percent"] = str(difference / previous * 100)
    return result


def track_patient(case: TrackingInput) -> dict:
    """Return a proposed timeline; every association requires human review."""
    tracks: dict[str, _Track] = {}
    timeline = []
    for visit, report in enumerate(
        sorted(case.reports, key=lambda item: item.exam_date)
    ):
        existing = list(tracks.values())
        lesions = sorted(report.lesions, key=lambda item: item.lesion_id)
        proposals = [_propose(lesion, existing, visit) for lesion in lesions]
        marker_counts = Counter(_key(lesion.reported_lesion_id) for lesion in lesions)
        claims = Counter(
            candidate for proposal in proposals for candidate in proposal.candidates
        )
        observed, unresolved = set(), set()
        observations = []
        for lesion, proposal in zip(lesions, proposals, strict=True):
            track_id = None
            change = None
            candidates = proposal.candidates
            method = proposal.method
            marker = _key(lesion.reported_lesion_id)
            if marker and marker_counts[marker] > 1:
                method = "duplicate_reported_marker"
                status = "ambiguous"
            elif proposal.ambiguous:
                status = "ambiguous"
            elif any(claims[candidate] > 1 for candidate in candidates):
                method = "competing_observations"
                status = "ambiguous"
            elif candidates:
                status = "matched"
                track_id = candidates[0]
                change = _change(tracks[track_id], lesion, visit)
            else:
                status = "first_observation"
                track_id = f"T{len(tracks) + 1:03d}"
                tracks[track_id] = _Track(track_id)
            if track_id is not None:
                tracks[track_id].observe(lesion, report, visit)
                observed.add(track_id)
            else:
                unresolved.update(candidates)
            observations.append(
                {
                    "lesion": lesion.model_dump(mode="json"),
                    "status": status,
                    "track_id": track_id,
                    "method": method,
                    "candidate_track_ids": candidates,
                    "change": change,
                    "review_status": "pending",
                }
            )
        timeline.append(
            {
                "document_id": report.document_id,
                "exam_date": report.exam_date,
                "new_lesions": report.new_lesions,
                "source_evidence": report.model_dump(mode="json")["source_evidence"],
                "observations": observations,
                "unresolved_track_ids": sorted(unresolved - observed),
                "not_observed_track_ids": sorted(
                    {track.track_id for track in existing} - observed - unresolved
                ),
            }
        )
    return {
        "schema_version": "0.1.0",
        "patient_id": case.patient_id,
        "review_status": "pending",
        "timeline": timeline,
        "tracks": [
            {"track_id": track.track_id, "history": track.history}
            for track in tracks.values()
        ],
    }
