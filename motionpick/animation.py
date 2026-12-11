"""Render a cued token moving among five visually identical distractors."""
import io
import math
import secrets

from PIL import Image, ImageDraw, ImageFont


def render(*, easy=False):
    rng = secrets.SystemRandom()
    target = rng.randrange(6)
    slots = list(range(6))
    frames, durations = [], []
    font = ImageFont.load_default(size=19)

    def point(slot):
        angle = math.tau * slot / 6 - math.pi / 2
        radius = 58 if easy else 70
        return 100 + radius * math.cos(angle), 100 + radius * math.sin(angle)

    def frame(positions, duration, cue=False, labels=False):
        image = Image.new("RGB", (200, 200), "#111827")
        pen = ImageDraw.Draw(image)
        for token, (x, y) in enumerate(positions):
            if cue and token == target:
                pen.ellipse((x-19, y-19, x+19, y+19), outline="white", width=3)
            pen.ellipse((x-13, y-13, x+13, y+13), fill="#99f6e4")
            if labels:
                pen.text((x, y), str(slots[token]+1), font=font, anchor="mm", fill="#111827")
        frames.append(image)
        durations.append(duration)

    frame([point(s) for s in slots], 2300 if easy else 950, cue=True)
    for _ in range(1 if easy else 4):
        offset = rng.randrange(2)
        pairs = [(s, (s+1) % 6) for s in range(offset, 6, 2)]
        swaps = {}
        moving_pairs = ([pair for pair in pairs if target in pair] if easy
                        else rng.sample(pairs, rng.randint(1, 3)))
        for a, b in moving_pairs:
            swaps[a], swaps[b] = b, a
        for step in range(1, 13):
            positions = []
            angle = math.pi * step / 12
            for s in slots:
                x, y = point(s)
                u, v = point(swaps.get(s, s))
                dx, dy = (x-u)/2, (y-v)/2
                positions.append(((x+u)/2 + dx*math.cos(angle) - dy*math.sin(angle),
                                  (y+v)/2 + dx*math.sin(angle) + dy*math.cos(angle)))
            frame(positions, 120 if easy else 50)
        slots = [swaps.get(s, s) for s in slots]
    frame([point(s) for s in slots], 5000 if easy else 2400, labels=True)
    output = io.BytesIO()
    frames[0].save(output, format="GIF", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, disposal=2)
    return output.getvalue(), slots[target]+1
