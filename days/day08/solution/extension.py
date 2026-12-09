"""Forward simulation of the growing letters."""


def extend(seed: str, minimum: int) -> str:
    """Append reversed stretches, step by step, until at least minimum letters exist."""
    letters = list(seed)
    step = 1
    while len(letters) < minimum:
        if 2 * step - 1 > len(letters):
            raise ValueError(f"seed too short for step {step}: only {len(letters)} letters")
        stretch = letters[step - 1 : 2 * step - 1]
        letters.extend(reversed(stretch))
        step += 1
    return "".join(letters)
