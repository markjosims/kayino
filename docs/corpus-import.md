# Importing text and audio

Use `read corpus.csv` in the Kayino REPL to import text, audio clips, or both. Each row can contain text alone, an audio clip alone, or a clip paired with text.

## File formats

| Extension | Layout |
| --- | --- |
| `.txt` | One text record per line. |
| `.csv` | A comma-separated table with a header row. |
| `.tsv` | A tab-separated table with a header row. |
| `.json` | An array of objects, one object per row. |
| `.jsonl` | One JSON object per line. |

## Fields

Use these exact, case-sensitive column names or object keys. Kayino prints an `unused columns` warning listing any extra names and ignores those fields.

| Field | Value | When to supply it |
| --- | --- | --- |
| `text` | Text string | Supply it to create a text record or link a clip to that text. |
| `translation` | Translation string | Optional for rows with text. |
| `audio` | Path to an existing audio file | Supply it to import a clip. Relative paths resolve from Kayino's working directory. |
| `start_s` | Clip start in seconds | Required for a clip. Use `0` to start at the beginning of the file. |
| `duration_s` | Clip length in seconds | Required for a clip. Use a positive number. |
| `language` | Free-text language label | Optional for audio clips. |
| `speaker` | Free-text speaker label | Optional for audio clips. |

Audio files must be readable by SoundFile and use **16 kHz mono** audio. Use a nonnegative start and make sure `start_s + duration_s` stays within the recording. For example, a start of `0.5` and a duration of `1.0` select audio from 0.5 to 1.5 seconds.

When the file includes an `audio` column or key, the import must also include `start_s` and `duration_s`, or Kayino raises `CorpusReadError`. If an individual row is missing a path or timestamp, Kayino skips that row's audio clip and still imports any text on the row.

## Pairing clips with text

Put the clip fields and `text` on the same row to link them. Repeated text within the same import creates a single text record, and the clips share that record's internal ID. Give repeated text the same translation on every occurrence, or leave the translation blank on every occurrence. Conflicting translation values raise `DuplicateStructError`.

This CSV imports two clips tied to “Good morning”, one standalone text, and one unlinked clip. It assumes `recording.wav` is in the working directory and is at least three seconds long.

```csv
text,translation,audio,start_s,duration_s,language,speaker
Good morning,Buenos días,recording.wav,0,0.9,English,Speaker A
Good morning,Buenos días,recording.wav,1.2,0.8,English,Speaker B
Thank you,Gracias,,,,,
,,recording.wav,2.5,0.5,English,Speaker A
```
