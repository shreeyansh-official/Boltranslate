# Preserving Critical Details in Marathi–English Translation of Mixed-Language Speech

**Project prototype:** BolTranslate  
**Domain:** Electronics repair conversations  
**Degree project:** Computer Engineering

## Abstract

A translation can read fluently while changing a repair quote, pickup day, measurement, or part name. BolTranslate translates Marathi input containing English terms and checks whether supported details survive. The application accepts editable text and audio, uses Whisper Small to transcribe speech, and uses NLLB-200 Distilled 600M for Marathi-to-English translation. A deterministic checker compares the transcript with the output. When a supported detail changes, the system attempts a guarded second translation using numbered placeholders. The evaluation compares field retention on the same inputs with and without this retry.

## Objectives

1. Support both typed text and speech through one browser workflow.
2. Detect missing, altered and newly introduced supported details.
3. Try to protect recognized details during translation and surface unresolved differences for review.
4. Measure the translation component and speech-to-translation pipeline separately.

## Architecture

```mermaid
flowchart LR
    Audio["Microphone or audio clip"] --> ASR["Whisper Small"]
    ASR --> Source["Editable Marathi transcript"]
    Text["Typed Marathi or mixed text"] --> Source
    Source --> Base["NLLB baseline translation"]
    Source --> Check["Compare recognized details"]
    Base --> Check
    Check -->|Details differ| Retry["Translate with numbered placeholders"]
    Retry --> Verify["Restore and validate details"]
    Check -->|Details match| View["English translation and detail report"]
    Verify --> View
```

Audio is decoded into bounded mono PCM. The transcript is editable because speech recognition may mishear a number or proper noun before the translation stage sees it. Text requests stay within 500 characters to keep inference latency and output length manageable.

## Method

1. Normalize Devanagari digits and a fixed set of written Marathi prices. Extract supported prices, measurement units, numeric dates, weekdays, model identifiers and part aliases.
2. Translate the original input with NLLB. Compare the multisets of recognized details, including repeated values.
3. When the baseline differs, replace recognized source spans with numbered placeholders and translate again. Restore canonical field values only if every expected placeholder survives exactly once.
4. Accept the retry only when the extracted details now match the source. Otherwise keep the baseline and expose the mismatch. The user can review and correct the source before running another translation.

Canonical matching treats “Rs 800” and “₹800” as the same detail. Preserving a field value does not establish that the model preserved the surrounding sentence meaning, order, negation or which part a price relates to.

## Experiment

The paired text benchmark uses 160 generated cases across three families: repair quotes, approval requests and bench instructions. Each row has a source, English reference and explicit expected details. The audio benchmark contains 24 sentences synthesized with Marathi MMS-TTS, each with a clean clip and a clip with added white noise. These fixtures are reproducible and do not include personal recordings.

- **Detail recall** is matched expected field occurrences divided by total expected field occurrences.
- **Exact cases** count rows containing every expected occurrence and no unexpected recognized occurrences.
- **Extra fields** count recognized occurrences beyond the annotations.
- For audio, transcript detail recall shows how much of the annotated detail set reaches the translator. The benchmark uses unedited transcripts for both translation variants.

These metrics use the same fixed vocabulary to read outputs across both variants. The benchmark is diagnostic and template-based. It includes no blinded assessment by Marathi speakers. It cannot establish general translation quality, performance in a repair shop, or accuracy across different accents and recording conditions.

## Results

| Text benchmark, 160 cases | NLLB baseline | Detail-preserving output |
| --- | ---: | ---: |
| Matched annotated details | 462 / 480 | 480 / 480 |
| Detail recall | 96.25% | 100% |
| Cases with exact detail match | 150 / 160 | 160 / 160 |
| Extra recognized details | 0 | 0 |

The retry was applied successfully in 10 text cases and recovered 18 annotated details. This result measures retention on the configured templates. It does not certify the meaning or readability of the resulting English.

| Synthetic audio benchmark, 48 clips | Whisper transcript | NLLB baseline | Detail-preserving output |
| --- | ---: | ---: | ---: |
| Matched annotated details | 20 / 144 | 38 / 144 | 38 / 144 |
| Detail recall | 13.89% | 26.39% | 26.39% |
| Clips with exact detail match | 0 | 0 | 0 |
| Extra recognized details | 0 | 21 | 20 |

The retry reduced extra recognized details by one without improving audio detail recall. The translation model can sometimes recover an intended detail from a misspelled transcript, so the transcript score is not a strict upper bound on translation recall. The speaker's original wording remains necessary for reliable verification. Review the editable transcript before relying on a quote, date or specification. The synthetic voice and artificial noise limit how well these scores generalize to human speech.

## Demonstration

Click **Try an example**, translate it, and inspect the part, price and pickup day. Then upload the synthetic WAV supplied with the project, review the transcript, and translate. Explain where an error entered the pipeline by comparing the recorded reference, transcript, translation and detail report.

## Further evaluation

Collect consented recordings across speakers and evaluate with speakers entirely held out from rule development. Ask bilingual reviewers to judge sentence meaning and the association of each price with the correct repair. Compare against other Marathi-capable translation models with a larger and more varied data set.

The project evaluates an implementation and its behavior. Patent novelty requires a separate prior-art search.

## References

- [Costa-jussà et al., No Language Left Behind](https://arxiv.org/abs/2207.04672)
- [Radford et al., Robust Speech Recognition via Large-Scale Weak Supervision](https://arxiv.org/abs/2212.04356)
- [NLLB-200 distilled model card](https://huggingface.co/facebook/nllb-200-distilled-600M)
- [AI4Bharat IndicTrans2](https://github.com/AI4Bharat/IndicTrans2)
- [Marathi MMS-TTS model card](https://huggingface.co/facebook/mms-tts-mar)
