# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Retain the source throughout the second seed endpoint products."""
REPLACED_FUNCTIONS = ('last_seed_closing.Puncture (ordinal 2)',)


def install(core, mux, expected_source_sha256):
    assert core.digest(__file__) == expected_source_sha256
    return core.site(mux, 'last_seed', 2, 1, 'P4BL')
