"""Brain factory: choose the pet's personality with the BRAIN env var."""


def get_brain(name):
    name = (name or "rule").lower()
    if name == "claude":
        from .claude import ClaudeBrain
        return ClaudeBrain()
    from .rule import RuleBrain
    return RuleBrain()
