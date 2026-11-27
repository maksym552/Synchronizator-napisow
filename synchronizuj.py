from __future__ import annotations

import argparse
import os
import re
import statistics
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ARGOS_DIR = ROOT / "Argos"
ARGOS_DATA = ARGOS_DIR / "data"
ARGOS_RUNTIME = ARGOS_DIR / "runtime"

# Keep Argos models, configuration, and cache beside this script on Windows and Linux.
os.environ["XDG_DATA_HOME"] = str(ARGOS_DATA)
os.environ["XDG_CONFIG_HOME"] = str(ARGOS_DIR / "config")
os.environ["XDG_CACHE_HOME"] = str(ARGOS_DIR / "cache")
os.environ["ARGOS_PACKAGES_DIR"] = str(ARGOS_DATA / "argos-translate" / "packages")

# Prefer the bundled Python package, but allow a normal system installation too.
if (ARGOS_RUNTIME / "argostranslate" / "__init__.py").exists():
    sys.path.insert(0, str(ARGOS_RUNTIME))

import argostranslate.translate


class KeepCueIntact:
    def split_sentences(self, text: str) -> list[str]:
        return [text] if text else []


@dataclass
class Cue:
    start: float
    end: float
    text: str
    line: int
    fields: list[str] | None = None


def to_seconds(value: str) -> float:
    value = value.strip().replace(',', '.')
    hours, minutes, seconds = value.split(':')
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def to_time(value: float, ass: bool = False) -> str:
    ticks = round(max(0, value) * (100 if ass else 1000))
    scale = 100 if ass else 1000
    hours, ticks = divmod(ticks, 3600 * scale)
    minutes, ticks = divmod(ticks, 60 * scale)
    seconds, fraction = divmod(ticks, scale)
    separator = '.' if ass else ','
    digits = 2 if ass else 3
    return f'{hours}:{minutes:02}:{seconds:02}{separator}{fraction:0{digits}}'


def clean(text: str) -> str:
    text = re.sub(r'\{[^}]*\}|<[^>]*>', ' ', text)
    return re.sub(r'\\[Nn]', ' ', text).strip()


def read_subtitles(path: Path) -> tuple[list[str], list[Cue], bool]:
    lines = path.read_text(encoding='utf-8-sig', errors='replace').splitlines(keepends=True)
    ass = path.suffix.lower() in {'.ass', '.ssa'}
    cues: list[Cue] = []
    if ass:
        for i, line in enumerate(lines):
            if not line.startswith('Dialogue:'):
                continue
            fields = line[len('Dialogue:'):].lstrip().rstrip('\r\n').split(',', 9)
            if len(fields) == 10:
                try:
                    cues.append(Cue(to_seconds(fields[1]), to_seconds(fields[2]), fields[9], i, fields))
                except ValueError:
                    pass
    else:
        text = ''.join(lines)
        for match in re.finditer(r'(?ms)(?:\A|\r?\n\s*\r?\n)(\s*\d+\s*\r?\n)?\s*(\d{1,2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,.]\d{3})[^\r\n]*\r?\n(.*?)(?=\r?\n\s*\r?\n|\Z)', text):
            try:
                cues.append(Cue(to_seconds(match.group(2)), to_seconds(match.group(3)), match.group(4).replace('\n', ' '), -1))
            except ValueError:
                pass
    if not cues:
        raise ValueError(f'Nie znaleziono napisów w pliku: {path}')
    return lines, cues, ass


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def score(a: str, b: str) -> float:
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0.0
    overlap = len(set(wa) & set(wb)) / len(set(wa) | set(wb))
    order = SequenceMatcher(None, ' '.join(wa), ' '.join(wb)).ratio()
    return 0.55 * overlap + 0.45 * order


def windows(cues: list[Cue], size: int = 3) -> list[tuple[float, str]]:
    return [(cues[i].start, ' '.join(clean(c.text) for c in cues[i:i + size]))
            for i in range(len(cues) - size + 1)]


def estimate(reference: list[Cue], target: list[Cue]) -> tuple[float, float]:
    translation = argostranslate.translate.get_translation_from_codes('pl', 'en')
    underlying = getattr(translation, 'underlying', translation)
    underlying.sentencizer = KeepCueIntact()
    translated = [Cue(c.start, c.end, translation.translate(clean(c.text)), c.line) for c in target]
    ref_windows, target_windows = windows(reference), windows(translated)
    offsets = []
    for target_time, target_text in target_windows:
        best = max(((score(target_text, ref_text), ref_time)
                    for ref_time, ref_text in ref_windows), default=(0, 0))
        if best[0] >= 0.31:
            offsets.append((best[1] - target_time, best[0]))
    if len(offsets) < 3:
        raise ValueError('Za mało dopasowanych fragmentów. Sprawdź języki i pliki napisów.')
    offsets.sort(key=lambda item: item[1], reverse=True)
    strongest = offsets[:15]
    center = statistics.median(item[0] for item in strongest)
    matches = [item for item in strongest if abs(item[0] - center) <= 0.75]
    if len(matches) < 3:
        raise ValueError('Dopasowania wskazują różne przesunięcia; wynik jest niepewny.')
    return statistics.median(item[0] for item in matches), sum(x[1] for x in matches) / len(matches)


def save_shifted(path: Path, lines: list[str], cues: list[Cue], offset: float, ass: bool, output: Path) -> None:
    if ass:
        for cue in cues:
            fields = cue.fields
            if fields:
                fields[1] = to_time(cue.start + offset, True)
                fields[2] = to_time(cue.end + offset, True)
                lines[cue.line] = 'Dialogue: ' + ','.join(fields) + ('\n' if lines[cue.line].endswith('\n') else '')
        output.write_text(''.join(lines), encoding='utf-8-sig')
    else:
        text = ''.join(lines)
        pattern = re.compile(r'(\d{1,2}:\d{2}:\d{2}[,.]\d{3})(\s*-->\s*)(\d{1,2}:\d{2}:\d{2}[,.]\d{3})')
        count = 0
        def replace(match: re.Match[str]) -> str:
            nonlocal count
            count += 1
            return to_time(to_seconds(match.group(1)) + offset) + match.group(2) + to_time(to_seconds(match.group(3)) + offset)
        output.write_text(pattern.sub(replace, text), encoding='utf-8-sig')
        if count == 0:
            raise ValueError('Nie udało się zapisać czasów SRT.')


def synchronize_files(
    org: str | Path,
    do_zsynchronizowania: str | Path,
    output: str | Path | None = None,
    override: bool = False,
) -> tuple[Path, float, float]:
    """Synchronize two subtitle files and return (output_path, offset, confidence)."""
    org = Path(org)
    target_path = Path(do_zsynchronizowania)
    supported = {'.srt', '.ass', '.ssa'}
    if org.suffix.lower() not in supported or target_path.suffix.lower() not in supported:
        raise ValueError('Obsługiwane formaty: SRT, ASS i SSA.')

    _, reference, _ = read_subtitles(org)
    lines, target, ass = read_subtitles(target_path)
    offset, confidence = estimate(reference, target)

    if override:
        output_path = target_path
    elif output is None:
        output_path = target_path.with_name(target_path.stem + '.synced' + target_path.suffix)
    else:
        output_path = Path(output)
    if output_path.suffix.lower() != target_path.suffix.lower():
        output_path = output_path.with_suffix(target_path.suffix)

    save_shifted(target_path, lines, target, offset, ass, output_path)
    return output_path, offset, confidence


def main() -> None:
    parser = argparse.ArgumentParser(description='Synchronizuje napisy docelowe z napisami wzorcowymi (polski na angielski).')
    parser.add_argument('org', type=Path, help='Napisy wzorcowe, po angielsku')
    parser.add_argument('do_zsynchronizowania', type=Path, help='Napisy po polsku do przesunięcia')
    parser.add_argument('-o', '--output', type=Path, help='Plik wynikowy; domyślnie obok napisów docelowych')
    parser.add_argument('--override', action='store_true', help='Nadpisz plik do_zsynchronizowania')
    args = parser.parse_args()

    try:
        output, offset, confidence = synchronize_files(
            args.org,
            args.do_zsynchronizowania,
            args.output,
            args.override,
        )
    except ValueError as error:
        parser.error(str(error))
    print(f'Przesunięcie: {offset:+.3f} s | ocena dopasowania: {confidence:.3f}')
    print(f'Zapisano: {output}')


if __name__ == '__main__':
    main()




