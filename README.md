# NG8 Music Enhancer for ComfyUI

**Version 1.1.0**

AI-powered music composition and prompt enhancement using local Ollama models with native ACE-Step 1.5 and XL workflows.

Created by Network-Guy8.

## Features

- Local AI-powered music composition
- Natural-language song descriptions
- Automatic lyrics and musical style generation
- BPM, duration, time signature, language and key selection
- Individual parameter locks
- Instrumental composition support
- Generated settings preview
- Automatic Ollama model discovery
- Configurable local or remote Ollama server
- No additional pip dependencies

## Installation

From your ComfyUI directory:

    cd custom_nodes
    git clone https://github.com/Network-Guy8/ComfyUI-NG8-Music-Enhancer.git

Restart ComfyUI and search for:

    NG8 ACE-Step Music Enhancer

## Requirements

- ComfyUI with native ACE-Step 1.5 support
- Ollama with a compatible language model
- ACE-Step audio generation models

Ollama runs at http://127.0.0.1:11434 by default.

## Composition Modes

| Mode | Description |
|---|---|
| Simple | Generate a composition from a natural-language song description. |
| Auto | Automatically generate unlocked musical parameters. |
| Enhance | Enhance existing settings while preserving supplied lyrics and locked parameters. |
| Manual | Pass musical parameters through without contacting Ollama. |

## NG8 Music Studio

An example all-in-one music generation workflow is included:

    workflows/NG8_Music_Studio_AIO_v5.json

Import the JSON file into ComfyUI.

Additional models or custom nodes may be required by the workflow.

## Manual Wiring

Connect the seven matching outputs to TextEncodeAceStepAudio1.5:

- Tags
- Lyrics
- BPM
- Duration
- Time signature
- Language
- Key scale

Also connect duration to the seconds input on Empty Ace Step 1.5 Latent Audio.

The three dropdown outputs use COMBO rather than STRING.

## Notes

- Supports target durations from 1 to 600 seconds.
- Exact musical timing depends on the audio generation model.
- Instrumental mode is a composition preference, not a guarantee of no vocals.
- Change the seed to request another composition.
- Ollama errors are reported rather than silently ignored.

Developed and tested using a live ComfyUI and Ollama installation.

## Credits

- ComfyUI
- ACE-Step
- Ollama
- Network-Guy8
