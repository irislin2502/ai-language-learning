def calculate_next_review(ease_factor: float, interval: int, repetitions: int, quality: int):
    """SM-2 algorithm. quality: 0-5"""
    if quality < 3:
        # Reset
        new_reps = 0
        new_interval = 1
        new_ef = max(1.3, ease_factor - 0.2)
    else:
        new_reps = repetitions + 1
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval * ease_factor)
        new_ef = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        new_ef = max(1.3, new_ef)

    return new_ef, new_interval, new_reps
