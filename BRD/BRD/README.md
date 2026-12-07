# BRD Generation Module
This module handles automated Business Requirements Document (BRD) generation from MS Access projects.
It performs static analysis, extracts project facts, calls the configured shared LLM provider,
and renders an A4-styled standalone HTML document at `BRD/output/<project-name>/BRD.html`.
