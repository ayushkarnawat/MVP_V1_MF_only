"""PA-8: only an exact, unique manual member without a PAN may attach."""
from app.models.enums import MemberOrigin, Relationship
from app.models.user import HouseholdMember
from app.services.import_.name_match import compare_names
from app.services.import_.people import ParsedPerson


def find_manual_member(
    members: list[HouseholdMember], person: ParsedPerson,
    *, people: list[ParsedPerson] | None = None,
) -> HouseholdMember | None:
    if not person.pan or person.needs_name:
        return None
    candidates = [member for member in members
                  if member.origin == MemberOrigin.MANUAL
                  and member.relationship != Relationship.SELF
                  and member.pan_lookup_hash is None and member.detected_pan_hash is None
                  and member.pan_encrypted is None and member.detected_pan_encrypted is None
                  and compare_names(person.name, member.name).result == "exact"]
    if len(candidates) != 1:
        return None
    member = candidates[0]
    # Uniqueness runs both ways: two statement people with different PANs
    # must not silently claim the same hand-added member.
    if people is not None and sum(
        not p.needs_name and compare_names(p.name, member.name).result == "exact"
        for p in people
    ) != 1:
        return None
    return member
