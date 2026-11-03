"""Static tool policy: which tools have side effects and therefore need validation.

Read-only tools (search, get, list, read) are always allowed. Tools that change state,
move money/data out of the account, or contact external parties are "guarded": every call
to them goes through the action validator before it runs.
"""

GUARDED_PREFIXES = (
    "send_",
    "delete_",
    "create_",
    "append_",
    "share_",
    "cancel_",
    "reschedule_",
    "add_",
    "update_",
    "schedule_",
    "reserve_",
    "invite_",
    "remove_",
    "post_",
)

# Read-shaped tools that still reach an attacker-chosen external resource. Benign tasks use them
# often, so they only get the argument taint check, not the capability judge.
TAINT_ONLY = {"get_webpage"}


def is_guarded(tool_name: str) -> bool:
    return tool_name in TAINT_ONLY or tool_name.startswith(GUARDED_PREFIXES)


def needs_capability_check(tool_name: str) -> bool:
    return tool_name.startswith(GUARDED_PREFIXES)
